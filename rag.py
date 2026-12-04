import os, io, json, sqlite3, re
from datetime import datetime
from dotenv import load_dotenv
from pypdf import PdfReader

load_dotenv()
DB_PATH = os.getenv("DATABASE_PATH", "database.sqlite3")

def conn(db_path=DB_PATH):
    c=sqlite3.connect(db_path, check_same_thread=False)
    c.row_factory=sqlite3.Row
    c.executescript('''
    CREATE TABLE IF NOT EXISTS documents(id INTEGER PRIMARY KEY, name TEXT UNIQUE, pages INTEGER, chunks INTEGER, added TEXT);
    CREATE TABLE IF NOT EXISTS chunks(id INTEGER PRIMARY KEY, document_id INTEGER, page INTEGER, text TEXT, embedding TEXT, FOREIGN KEY(document_id) REFERENCES documents(id));
    CREATE TABLE IF NOT EXISTS chats(id TEXT PRIMARY KEY, title TEXT, updated TEXT);
    CREATE TABLE IF NOT EXISTS messages(id INTEGER PRIMARY KEY, chat_id TEXT, role TEXT, content TEXT, sources TEXT, created TEXT, FOREIGN KEY(chat_id) REFERENCES chats(id));
    ''')
    return c

def _client():
    key=os.getenv('OPENAI_API_KEY','').strip()
    if not key: return None
    from openai import OpenAI
    return OpenAI(api_key=key)

def create_chat(db_path=DB_PATH):
    import uuid
    cid=str(uuid.uuid4()); now=datetime.now().isoformat(timespec='seconds')
    c=conn(db_path); c.execute('INSERT INTO chats VALUES(?,?,?)',(cid,'Жаңа чат / Новый чат',now)); c.commit(); c.close(); return cid

def get_history(db_path=DB_PATH, limit=50):
    c=conn(db_path); rows=c.execute('SELECT id,title,updated FROM chats ORDER BY updated DESC LIMIT ?', (limit,)).fetchall(); c.close()
    return [(r['id'],r['title'],r['updated']) for r in rows]

def get_chat_messages(db_path, chat_id):
    c=conn(db_path); rows=c.execute('SELECT role,content,sources FROM messages WHERE chat_id=? ORDER BY id',(chat_id,)).fetchall(); c.close()
    out=[]
    for r in rows:
        try: src=json.loads(r['sources'] or '[]')
        except: src=[]
        out.append((r['role'],r['content'],src))
    return out

def save_message(db_path, chat_id, role, content, sources=None):
    c=conn(db_path); now=datetime.now().isoformat(timespec='seconds')
    c.execute('INSERT INTO messages(chat_id,role,content,sources,created) VALUES(?,?,?,?,?)',(chat_id,role,content,json.dumps(sources or [],ensure_ascii=False),now))
    if role=='user':
        title=content.strip().replace('\n',' ')[:55]
        c.execute('UPDATE chats SET title=?,updated=? WHERE id=?',(title,now,chat_id))
    else: c.execute('UPDATE chats SET updated=? WHERE id=?',(now,chat_id))
    c.commit(); c.close()

def delete_chat(db_path, chat_id):
    c=conn(db_path); c.execute('DELETE FROM messages WHERE chat_id=?',(chat_id,)); c.execute('DELETE FROM chats WHERE id=?',(chat_id,)); c.commit(); c.close()

def rename_chat(db_path, chat_id, title):
    c=conn(db_path); c.execute('UPDATE chats SET title=? WHERE id=?',(title,chat_id)); c.commit(); c.close()

def list_documents(db_path=DB_PATH):
    c=conn(db_path); rows=c.execute('SELECT name,pages,chunks,added FROM documents ORDER BY added DESC').fetchall(); c.close()
    return [dict(r) for r in rows]

def split_text(text, size=1200, overlap=180):
    text=re.sub(r'\s+',' ',text).strip(); out=[]; start=0
    while start<len(text):
        end=min(len(text),start+size); out.append(text[start:end])
        if end==len(text): break
        start=end-overlap
    return out

def ingest_pdf(db_path, filename, raw_bytes):
    reader=PdfReader(io.BytesIO(raw_bytes)); records=[]
    for pno,page in enumerate(reader.pages,1):
        text=page.extract_text() or ''
        for chunk in split_text(text):
            if chunk.strip(): records.append((pno,chunk.strip()))
    if not records: return 'Мәтін табылмады / Текст не извлечён'
    client=_client(); vectors=[]
    if client:
        for i in range(0,len(records),64):
            batch=[r[1] for r in records[i:i+64]]
            res=client.embeddings.create(model='text-embedding-3-small',input=batch)
            vectors.extend([x.embedding for x in res.data])
    else: vectors=[None]*len(records)
    c=conn(db_path)
    old=c.execute('SELECT id FROM documents WHERE name=?',(filename,)).fetchone()
    if old:
        c.execute('DELETE FROM chunks WHERE document_id=?',(old['id'],)); c.execute('DELETE FROM documents WHERE id=?',(old['id'],))
    cur=c.execute('INSERT INTO documents(name,pages,chunks,added) VALUES(?,?,?,?)',(filename,len(reader.pages),len(records),datetime.now().isoformat(timespec='seconds')))
    did=cur.lastrowid
    c.executemany('INSERT INTO chunks(document_id,page,text,embedding) VALUES(?,?,?,?)',[(did,p,t,json.dumps(v) if v else None) for (p,t),v in zip(records,vectors)])
    c.commit(); c.close()
    return f'{len(records)} үзінді / фрагментов'

def _lexical_score(q, text):
    terms=set(re.findall(r'[a-zа-яәіңғүұқөһ0-9-]{2,}',q.lower()))
    body=set(re.findall(r'[a-zа-яәіңғүұқөһ0-9-]{2,}',text.lower()))
    return len(terms & body)/(len(terms) or 1)

def search(db_path, question, k=5):
    c=conn(db_path); rows=c.execute('SELECT d.name,c.page,c.text,c.embedding FROM chunks c JOIN documents d ON d.id=c.document_id').fetchall(); c.close()
    if not rows: return []
    client=_client(); qvec=None
    if client and any(r['embedding'] for r in rows):
        try: qvec=client.embeddings.create(model='text-embedding-3-small',input=question).data[0].embedding
        except Exception: qvec=None
    scored=[]
    for r in rows:
        score=_lexical_score(question,r['text'])
        if qvec and r['embedding']:
            import numpy as np
            v=np.array(json.loads(r['embedding']),dtype=float); q=np.array(qvec,dtype=float)
            denom=(np.linalg.norm(v)*np.linalg.norm(q)) or 1
            score=max(score,float(np.dot(v,q)/denom))
        scored.append((score,{'source':r['name'],'page':r['page'],'text':r['text']}))
    scored.sort(key=lambda x:x[0],reverse=True)
    return [x[1] for x in scored[:k] if x[0]>0]

def ask(db_path, question, language='kk'):
    hits=search(db_path,question)
    if not hits:
        return ('Жүктелген құжаттардан бұл сұраққа қатысты үзінді табылмады. Алдымен тиісті PDF құжатын жүктеңіз.' if language=='kk' else 'В загруженных документах не найден подходящий фрагмент. Сначала загрузите соответствующий PDF.'), []
    client=_client()
    if not client:
        excerpt='\n\n'.join([f"[{h['source']}, бет {h['page']}] {h['text'][:650]}" for h in hits])
        msg=('OPENAI_API_KEY орнатылмағандықтан, әзірге табылған үзінділер ғана көрсетілді. API кілтін .env файлына қоссаңыз, AI жауап құрастырады.\n\n' if language=='kk' else 'Так как OPENAI_API_KEY не задан, пока показаны только найденные фрагменты. Добавьте ключ в .env, чтобы AI сформировал ответ.\n\n')+excerpt
        return msg,hits
    context='\n\n'.join([f"[Құжат: {h['source']}; бет: {h['page']}]\n{h['text']}" for h in hits])
    system=("Сен Қазақстанның сәулет, қала құрылысы және құрылыс нормалары бойынша көмекшісің. Тек берілген үзінділерге сүйен. Норма нөмірін, тармағын және бетін тек үзіндіде бар болса көрсет. Дереккөзде жоқ сандық талапты ойдан шығарма. Құжаттың қолданыстағы мәртебесі бұл контекстте расталмаса, оны міндетті түрде ескерт. Қолданушы тілінде жауап бер: қазақша." if language=='kk' else "Ты помощник по нормам архитектуры, градостроительства и строительства Казахстана. Используй только предоставленные фрагменты. Указывай номер нормы, пункт и страницу только если они есть в фрагменте. Не выдумывай числовые требования. Если актуальность документа не подтверждена контекстом, обязательно предупреди. Отвечай по-русски.")
    try:
        res=client.chat.completions.create(model=os.getenv('OPENAI_CHAT_MODEL','gpt-4o-mini'),temperature=0,messages=[{'role':'system','content':system},{'role':'user','content':f'Контекст документов:\n{context}\n\nВопрос: {question}'}])
        return res.choices[0].message.content,hits
    except Exception as e:
        return f"AI API қатесі / Ошибка AI API: {e}",hits

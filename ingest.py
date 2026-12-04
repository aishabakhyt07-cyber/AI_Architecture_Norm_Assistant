"""CLI: index PDFs from ./data into the local SQLite knowledge base."""
import os
from rag import ingest_pdf

DATA_DIR='data'
for filename in os.listdir(DATA_DIR):
    if filename.lower().endswith('.pdf'):
        path=os.path.join(DATA_DIR,filename)
        with open(path,'rb') as f: raw=f.read()
        print(filename, '->', ingest_pdf('database.sqlite3',filename,raw))

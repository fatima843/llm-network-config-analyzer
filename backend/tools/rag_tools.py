from __future__ import annotations
import os, re
from typing import Any, Dict, List, Optional

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

def _read_text(path: str) -> str:
    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        return f.read()

def _read_pdf(path: str) -> str:
    try:
        from pypdf import PdfReader
    except Exception:
        return ""
    try:
        reader=PdfReader(path)
        out=[]
        for p in reader.pages[:60]:
            out.append(p.extract_text() or "")
        return "\n".join(out)
    except Exception:
        return ""

def _chunk(text: str, doc_id: str) -> List[Dict[str, Any]]:
    text=text.replace("\r\n","\n").replace("\r","\n")
    # chunk by headings
    if re.search(r"^\s*#+\s+", text, re.MULTILINE):
        parts=re.split(r"(?m)^\s*(#+\s+.+)$", text)
        chunks=[]
        title="intro"
        buf=[]
        for part in parts:
            if re.match(r"^\s*#+\s+.+$", part):
                if buf:
                    chunks.append({"doc_id":doc_id,"chunk_id":title,"text":"\n".join(buf).strip()})
                title=re.sub(r"\W+","_", part.strip())[:48]
                buf=[part.strip()]
            else:
                buf.append(part)
        if buf:
            chunks.append({"doc_id":doc_id,"chunk_id":title,"text":"\n".join(buf).strip()})
        return _split_large(chunks)
    # paragraph chunking
    paras=[p.strip() for p in text.split("\n\n") if p.strip()]
    chunks=[]
    acc=""; idx=0
    for p in paras:
        if len(acc)+len(p)+2 > 1600 and acc:
            chunks.append({"doc_id":doc_id,"chunk_id":f"p{idx}","text":acc})
            idx += 1
            acc=p
        else:
            acc=(acc+"\n\n"+p).strip()
    if acc:
        chunks.append({"doc_id":doc_id,"chunk_id":f"p{idx}","text":acc})
    return chunks

def _split_large(chunks: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    out=[]
    for c in chunks:
        t=c["text"]
        if len(t)<=1800:
            out.append(c); continue
        paras=[p.strip() for p in t.split("\n\n") if p.strip()]
        acc=""; idx=0
        for p in paras:
            if len(acc)+len(p)+2 > 1800 and acc:
                out.append({"doc_id":c["doc_id"],"chunk_id":f"{c['chunk_id']}_{idx}","text":acc})
                idx += 1
                acc=p
            else:
                acc=(acc+"\n\n"+p).strip()
        if acc:
            out.append({"doc_id":c["doc_id"],"chunk_id":f"{c['chunk_id']}_{idx}","text":acc})
    return out

class _Index:
    def __init__(self):
        self.dir=None
        self.vec=None
        self.mat=None
        self.chunks=[]

    def build(self, docs_dir: str):
        chunks=[]
        for root,_,files in os.walk(docs_dir):
            for fn in files:
                if fn.startswith("."): 
                    continue
                ext=os.path.splitext(fn)[1].lower()
                if ext not in (".md",".txt",".pdf"):
                    continue
                path=os.path.join(root, fn)
                doc_id=os.path.relpath(path, docs_dir)
                text=_read_pdf(path) if ext==".pdf" else _read_text(path)
                if not text.strip():
                    continue
                chunks.extend(_chunk(text, doc_id))
        texts=[c["text"] for c in chunks]
        self.vec=TfidfVectorizer(stop_words="english", max_features=6000)
        self.mat=self.vec.fit_transform(texts) if texts else None
        self.chunks=chunks
        self.dir=docs_dir

    def search(self, query: str, k: int, max_chars: int):
        if self.mat is None or self.vec is None:
            return []
        qv=self.vec.transform([query])
        sims=cosine_similarity(qv, self.mat).flatten()
        idx=sims.argsort()[::-1][:k]
        hits=[]
        for i in idx:
            c=self.chunks[int(i)]
            hits.append({"doc_id":c["doc_id"],"chunk_id":c["chunk_id"],"score":float(sims[int(i)]),"text":c["text"][:max_chars]})
        return hits

_INDEX=_Index()

def rag_retrieve_local(query: str, docs_dir: str, k: int=3, max_chars: int=1600) -> Dict[str, Any]:
    if _INDEX.dir != docs_dir:
        _INDEX.build(docs_dir)
    return {"hits": _INDEX.search(query, k, max_chars), "docs_dir": docs_dir, "k": k}

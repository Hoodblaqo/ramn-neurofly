from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from pathlib import Path
import os, re, shlex, subprocess, uuid

ROOT = Path(os.environ.get('NEUROFLY_DATA', '/tmp/neurofly-data')).resolve()
ROOT.mkdir(parents=True, exist_ok=True)
app = FastAPI(title='RAMN NEUROFLY API')

class FileInput(BaseModel):
    path: str
    content: str = ''
class TerminalInput(BaseModel):
    command: str

def session_root(sid: str) -> Path:
    if not re.fullmatch(r'[a-zA-Z0-9_-]{8,80}', sid):
        raise HTTPException(400, 'Invalid workspace id')
    p = (ROOT / sid).resolve()
    if ROOT not in p.parents:
        raise HTTPException(400, 'Invalid workspace')
    p.mkdir(parents=True, exist_ok=True)
    return p

def safe_path(base: Path, rel: str) -> Path:
    rel = rel.strip().lstrip('/')
    p = (base / rel).resolve()
    if p != base and base not in p.parents:
        raise HTTPException(400, 'Path escapes workspace')
    return p

@app.get('/api/health')
def health(): return {'ok': True, 'name': 'RAMN NEUROFLY', 'mode': 'workspace-mvp'}

@app.get('/api/files')
def list_files(sid: str):
    base = session_root(sid)
    out=[]
    for p in sorted(base.rglob('*')):
        if p.is_file(): out.append({'path':p.relative_to(base).as_posix(),'size':p.stat().st_size})
    return {'files':out}

@app.get('/api/file')
def read_file(sid: str, path: str):
    p=safe_path(session_root(sid),path)
    if not p.is_file(): raise HTTPException(404,'File not found')
    if p.stat().st_size > 1_000_000: raise HTTPException(413,'File too large for text editor')
    return {'path':path,'content':p.read_text(errors='replace')}

@app.post('/api/file')
def write_file(data: FileInput, sid: str):
    base=session_root(sid); p=safe_path(base,data.path)
    if len(data.content.encode()) > 1_000_000: raise HTTPException(413,'File too large')
    p.parent.mkdir(parents=True,exist_ok=True); p.write_text(data.content)
    return {'ok':True,'path':p.relative_to(base).as_posix()}

@app.delete('/api/file')
def delete_file(sid: str, path: str):
    p=safe_path(session_root(sid),path)
    if not p.is_file(): raise HTTPException(404,'File not found')
    p.unlink(); return {'ok':True}

@app.post('/api/terminal')
def terminal(data: TerminalInput, sid: str):
    base=session_root(sid)
    try: args=shlex.split(data.command)
    except ValueError as e: raise HTTPException(400,str(e))
    if not args: return {'output':''}
    allowed={'pwd','ls','cat','mkdir','touch','echo','python'}
    if args[0] not in allowed: raise HTTPException(403,'Command blocked. Allowed: pwd, ls, cat, mkdir, touch, echo, python --version')
    if args[0]=='python' and args[1:] != ['--version']:
        raise HTTPException(403,'Only `python --version` is enabled in this starter build')
    if args[0]=='pwd': return {'output':str(base)}
    if args[0]=='python': return {'output':subprocess.run(['python','--version'],capture_output=True,text=True,timeout=3).stdout or subprocess.run(['python','--version'],capture_output=True,text=True,timeout=3).stderr}
    if args[0]=='echo': return {'output':' '.join(args[1:])}
    if len(args)<2: raise HTTPException(400,'A workspace path is required')
    p=safe_path(base,args[1])
    if args[0]=='ls':
        target=p if p.is_dir() else p.parent
        if not target.exists(): raise HTTPException(404,'Directory not found')
        return {'output':'\n'.join(x.name + ('/' if x.is_dir() else '') for x in sorted(target.iterdir()))}
    if args[0]=='cat':
        if not p.is_file(): raise HTTPException(404,'File not found')
        return {'output':p.read_text(errors='replace')[:20000]}
    if args[0]=='mkdir': p.mkdir(parents=True,exist_ok=True)
    if args[0]=='touch': p.parent.mkdir(parents=True,exist_ok=True); p.touch(exist_ok=True)
    return {'output':'OK'}

@app.post('/api/upload')
async def upload(sid: str, file: UploadFile = File(...)):
    base=session_root(sid); folder=base/'inbox'; folder.mkdir(exist_ok=True)
    name=Path(file.filename or 'video.bin').name
    if len(name)>120: name=name[-120:]
    dest=safe_path(base,'inbox/'+name)
    size=0
    with dest.open('wb') as f:
        while chunk:=await file.read(1024*1024):
            size+=len(chunk)
            if size>200*1024*1024:
                dest.unlink(missing_ok=True); raise HTTPException(413,'Upload limit is 200 MB')
            f.write(chunk)
    return {'ok':True,'path':dest.relative_to(base).as_posix(),'filename':name,'bytes':size,'note':'Uploaded. Detailed frame/audio analysis is the next processing module.'}

app.mount('/', StaticFiles(directory='public', html=True), name='public')

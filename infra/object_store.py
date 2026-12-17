"""Content-addressed file storage for official texts and source files.

"Content-addressed" means a file is stored under the SHA-256 hash of its own bytes. The same
file is therefore stored once, however many times it is saved, and a stored file can never
change: different bytes would have a different name. This is the rule in docs/roadmap.md, M2,
step 2 ("Store official text as unchangeable").

Local layout (decision D4, docs/decisions.md): var/objects/<first 2 hash characters>/<full hash>.
The folder is not committed to git. A cloud object store replaces the folder later behind the
same three functions.

    from infra.object_store import ObjectStore
    store = ObjectStore()                      # var/objects in this repository
    key = store.put(b"...bytes...")            # returns the 64-character hash
    data = store.get(key)                      # the same bytes, checked against the hash
    store.has(key)                             # True or False
"""
import hashlib,os,tempfile

ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
import sys
if ROOT not in sys.path: sys.path.insert(0,ROOT)
from infra.paths import shared_var  # noqa: E402  the main checkout's var/, shared by worktrees (D123)

class CorruptObject(Exception):
    """A stored file no longer matches the hash it is stored under."""

class ObjectStore:
    def __init__(self,folder=None):
        self.folder=folder or os.environ.get('LRT_OBJECT_DIR') or shared_var('objects')
    def _path(self,key):
        if len(key)!=64 or any(c not in '0123456789abcdef' for c in key): raise ValueError('not a SHA-256 hash: %r'%key)
        return os.path.join(self.folder,key[:2],key)
    def put(self,data):
        """Store bytes. Return their hash. Storing the same bytes again changes nothing."""
        if not isinstance(data,(bytes,bytearray)): raise TypeError('put() takes bytes')
        key=hashlib.sha256(data).hexdigest();path=self._path(key)
        if os.path.exists(path): return key
        os.makedirs(os.path.dirname(path),exist_ok=True)
        fd,tmp=tempfile.mkstemp(dir=os.path.dirname(path),prefix='.part-')
        try:
            with os.fdopen(fd,'wb') as f: f.write(data);f.flush();os.fsync(f.fileno())
            os.replace(tmp,path)      # the file appears complete or not at all
            os.chmod(path,0o444)      # read-only: a stored file never changes
        finally:
            if os.path.exists(tmp): os.unlink(tmp)
        return key
    def has(self,key): return os.path.exists(self._path(key))
    def get(self,key):
        """Return the bytes stored under key. Raise KeyError if absent, CorruptObject if damaged."""
        path=self._path(key)
        if not os.path.exists(path): raise KeyError(key)
        with open(path,'rb') as f: data=f.read()
        if hashlib.sha256(data).hexdigest()!=key: raise CorruptObject(key)
        return data

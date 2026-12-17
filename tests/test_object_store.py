"""Tests for infra/object_store.py, the content-addressed file storage."""
import hashlib,os,tempfile,unittest
from infra.object_store import ObjectStore,CorruptObject

class ObjectStoreTest(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.s=ObjectStore(self.tmp.name)
    def tearDown(self):
        for d,_,fs in os.walk(self.tmp.name):
            for f in fs: os.chmod(os.path.join(d,f),0o644)
        self.tmp.cleanup()
    def test_put_returns_sha256_and_get_returns_same_bytes(self):
        data='SEC. 2. DEFINITIONS.\n'.encode();k=self.s.put(data)
        self.assertEqual(k,hashlib.sha256(data).hexdigest());self.assertEqual(self.s.get(k),data);self.assertTrue(self.s.has(k))
    def test_same_bytes_are_stored_once(self):
        a=self.s.put(b'same');b=self.s.put(b'same');self.assertEqual(a,b)
        self.assertEqual(sum(len(fs) for _,_,fs in os.walk(self.tmp.name)),1)
    def test_different_bytes_get_different_keys(self):
        self.assertNotEqual(self.s.put(b'30 days'),self.s.put(b'60 days'))
    def test_missing_key_raises_keyerror(self):
        with self.assertRaises(KeyError): self.s.get('0'*64)
        self.assertFalse(self.s.has('0'*64))
    def test_damaged_file_is_detected(self):
        k=self.s.put(b'official text');p=os.path.join(self.tmp.name,k[:2],k)
        os.chmod(p,0o644);open(p,'wb').write(b'altered text')
        with self.assertRaises(CorruptObject): self.s.get(k)
    def test_stored_file_is_read_only(self):
        k=self.s.put(b'x');p=os.path.join(self.tmp.name,k[:2],k)
        self.assertEqual(os.stat(p).st_mode&0o222,0)
    def test_bad_key_and_bad_input_are_rejected(self):
        with self.assertRaises(ValueError): self.s.get('../../etc/passwd')
        with self.assertRaises(TypeError): self.s.put('text, not bytes')

if __name__=='__main__': unittest.main()

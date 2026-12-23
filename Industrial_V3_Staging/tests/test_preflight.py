import hashlib,json,tempfile,unittest,zipfile
from pathlib import Path
from integration_preflight import archive_verify,stage,inspect,checkpoint,PreflightError,sha
class PreflightTests(unittest.TestCase):
    def setUp(self):self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)
    def tearDown(self):self.tmp.cleanup()
    def kit(self,*,name="file.txt",extra=None,corrupt=False):
        p=self.root/"kit.zip";data=b"test"
        manifest={"files":[{"name":name,"sha256":hashlib.sha256(data if not corrupt else b"wrong").hexdigest(),"bytes":len(data)}]}
        with zipfile.ZipFile(p,"w") as z:
            z.writestr(name,data);z.writestr("MANIFEST.json",json.dumps(manifest))
            if extra:z.writestr(extra,b"bad")
        return p
    def test_verified_stage(self):
        p=self.kit();d=self.root/"new"
        self.assertTrue(archive_verify(p,sha(p))["manifest_verified"])
        self.assertTrue(stage(p,d,sha(p))["verified_staged"])
        self.assertEqual((d/"file.txt").read_bytes(),b"test")
        self.assertFalse((d/"STAGE_INCOMPLETE").exists())
    def test_archive_hash(self):
        p=self.kit()
        with self.assertRaises(PreflightError):archive_verify(p,"0"*64)
    def test_member_hash(self):
        p=self.kit(corrupt=True)
        with self.assertRaises(PreflightError):archive_verify(p,sha(p))
    def test_invalid_unsafe_names(self):
        for bad in ("../secret","a/../../x","C:/x","a:secret","a\\b","a/CON","/abs","dir/file."):
            p=self.kit(name=bad)
            with self.assertRaises(PreflightError):archive_verify(p,sha(p))
    def test_duplicate_and_extra(self):
        for x in ("FILE.txt","unlisted.txt"):
            p=self.kit(extra=x)
            with self.assertRaises(PreflightError):archive_verify(p,sha(p))
    def test_no_overwrite(self):
        p=self.kit();d=self.root/"old";d.mkdir();(d/"keep").write_text("unchanged")
        with self.assertRaises(PreflightError):stage(p,d,sha(p))
        self.assertEqual((d/"keep").read_text(),"unchanged")
    def v2(self):
        d=self.root/"Industrial_HMI_V2";d.mkdir()
        (d/"SEIYTRON_Industrial_HMI_V2.project").write_bytes(b"fixture only")
        (d/"Start_Industrial_V2.ps1").write_text("fixture");return d
    def test_checkpoint(self):
        d=self.v2();r=inspect(self.root);self.assertEqual(r["project_bytes"],12)
        target=self.root/"V3";before=sha(d/"SEIYTRON_Industrial_HMI_V2.project")
        r=checkpoint(self.root,target)
        self.assertTrue(r["original_unchanged"]);self.assertEqual(sha(target/"SEIYTRON_Industrial_HMI_V2.project"),before)
        self.assertEqual(sha(d/"SEIYTRON_Industrial_HMI_V2.project"),before)
    def test_checkpoint_scope(self):
        self.v2()
        with self.assertRaises(PreflightError):checkpoint(self.root,self.root/"Industrial_HMI_V2")
        with self.assertRaises(PreflightError):checkpoint(self.root,self.root.parent/"outside")
    def test_missing_native(self):
        with self.assertRaises(PreflightError):inspect(self.root)
if __name__=='__main__':unittest.main()

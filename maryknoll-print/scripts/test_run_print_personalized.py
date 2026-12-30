import argparse, json, tempfile, unittest
from pathlib import Path
from reportlab.pdfgen.canvas import Canvas
import run_print as r

class IntegrationTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.dir=Path(self.tmp.name)
        self.source=self.dir/"sample.pdf"; c=Canvas(str(self.source));c.drawString(30,500,"SYNTHETIC");c.showPage();c.save()
        self.manifest=self.dir/"test.json";self.manifest.write_text(json.dumps({"recipients":[{"class":"2C","number":901,"name":"測試甲"},{"class":"2C","number":902,"name":"測試乙"}]}),encoding="utf-8")
        self.opts=argparse.Namespace(stop="end",cancel=False)
        self.spec={"pdf":str(self.source),"class":"2C","type":"a4","recipients_file":str(self.manifest),"sides":"simplex"}
    def tearDown(self):self.tmp.cleanup()
    def test_expanded_single_spool_for_two_recipients(self):
        jobs=r.expand_personalized(self.spec,self.opts,self.dir/"out")
        self.assertEqual(len(jobs),1); self.assertEqual(jobs[0]["copies"],1)
        self.assertTrue(jobs[0]["_personalized"]); self.assertEqual(jobs[0]["_recipient_count"],2)
        self.assertEqual(r.resolve_spec(jobs[0],self.opts)["account"],"Maths27/Maths272")
    def test_reject_extra_copies(self):
        with self.assertRaises(r.RunError):r.expand_personalized(dict(self.spec,copies=2),self.opts,self.dir/"out")
    def test_reject_wrong_account(self):
        with self.assertRaises(r.RunError):r.expand_personalized(dict(self.spec,account="CLI13"),self.opts,self.dir/"out")
    def test_booklet_is_two_jobs(self):
        jobs=r.expand_personalized(dict(self.spec,type="booklet"),self.opts,self.dir/"out")
        self.assertEqual(len(jobs),2);self.assertTrue(all(j["copies"]==1 and j["preset"]=="Booklet" for j in jobs))
    def test_plain_job_preserved(self):
        spec={"pdf":str(self.source),"class":"2C","type":"a4","copies":3}
        self.assertEqual(r.expand_personalized(spec,self.opts,self.dir/"out"),[spec])

if __name__=="__main__":unittest.main()

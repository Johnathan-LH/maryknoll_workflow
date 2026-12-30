import hashlib, json, tempfile, unittest
from pathlib import Path
from pypdf import PdfReader
from reportlab.pdfgen.canvas import Canvas
import personalize_pdf as p

class PersonalizeTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.dir=Path(self.tmp.name)
        self.people=[{"class":"2C","number":901,"name":"測試甲"},{"class":"2C","number":902,"name":"測試乙"}]
    def tearDown(self):
        self.tmp.cleanup()
    def source(self,n=1,occupied=False):
        f=self.dir/"worksheet.pdf"; c=Canvas(str(f),pagesize=(595,842))
        for i in range(n):
            c.drawString(35,815 if occupied else 740,"ORIGINAL QUESTION %d"%(i+1))
            c.showPage()
        c.save(); return f
    def texts(self,path):
        return [page.extract_text() for page in PdfReader(path).pages]
    def test_manifest_validates_class_and_duplicate(self):
        f=self.dir/"test.json"; f.write_text(json.dumps({"recipients":self.people}),encoding="utf-8")
        self.assertEqual(p.load_recipients(f,"2C"),self.people)
        with self.assertRaises(p.PersonalizeError): p.load_recipients(f,"2D")
        f.write_text(json.dumps({"recipients":[self.people[0],self.people[0]]}),encoding="utf-8")
        with self.assertRaises(p.PersonalizeError): p.load_recipients(f,"2C")
    def test_simplex_one_combined_job_preserves_source(self):
        f=self.source(); original=hashlib.sha256(f.read_bytes()).digest()
        jobs=p.build_jobs(f,self.people,self.dir/"out","a4","simplex")
        self.assertEqual(len(jobs),1)
        texts=self.texts(jobs[0]); self.assertEqual(len(texts),2)
        self.assertIn("測試甲",texts[0]); self.assertIn("901",texts[0]); self.assertIn("2C",texts[0])
        self.assertNotIn("測試乙",texts[0]); self.assertIn("測試乙",texts[1]); self.assertIn("ORIGINAL QUESTION",texts[0])
        self.assertEqual(original,hashlib.sha256(f.read_bytes()).digest())
    def test_duplex_odd_pages_insert_blank_between_students(self):
        jobs=p.build_jobs(self.source(3,True),self.people,self.dir/"out","a4","duplex")
        texts=self.texts(jobs[0]); self.assertEqual(len(texts),7)
        self.assertIn("測試甲",texts[2]); self.assertEqual(texts[3],""); self.assertIn("測試乙",texts[4])
        self.assertIn("ORIGINAL QUESTION 1",texts[4])
    def test_booklet_separate_jobs(self):
        jobs=p.build_jobs(self.source(3),self.people,self.dir/"out","booklet","duplex")
        self.assertEqual(len(jobs),2)
        self.assertTrue(all("測試甲" in t for t in self.texts(jobs[0])))
        self.assertTrue(all("測試乙" in t for t in self.texts(jobs[1])))
        self.assertTrue(all("測試" not in x.name for x in jobs))
    def test_occupied_header_preserves_page_size_and_content(self):
        f=self.source(1,True); jobs=p.build_jobs(f,self.people,self.dir/"out","a4","simplex")
        page=PdfReader(jobs[0]).pages[0]
        self.assertEqual((float(page.mediabox.width),float(page.mediabox.height)),(595,842))
        self.assertIn("ORIGINAL QUESTION",page.extract_text()); self.assertIn("測試甲",page.extract_text())
    def test_embedded_font(self):
        f=self.source();jobs=p.build_jobs(f,self.people,self.dir/"out","a4","simplex")
        page=PdfReader(jobs[0]).pages[0]
        fonts=page["/Resources"]["/Font"].get_object()
        embedded=[]
        for ref in fonts.values():
            obj=ref.get_object();desc=obj.get("/FontDescriptor")
            if desc and desc.get_object().get("/FontFile2"): embedded.append(desc)
        self.assertTrue(embedded,"Traditional Chinese font must be embedded")
    def test_existing_output_no_overwrite(self):
        f=self.source(); out=self.dir/"out";out.mkdir()
        p.build_jobs(f,self.people,out,"a4","simplex")
        with self.assertRaises(p.PersonalizeError): p.build_jobs(f,self.people,out,"a4","simplex")

if __name__=="__main__": unittest.main()

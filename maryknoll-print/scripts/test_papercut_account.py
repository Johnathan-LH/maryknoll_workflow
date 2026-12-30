import unittest
from PIL import Image, ImageDraw
import papercut_account as p

ACCOUNTS=("CLI13","CLI14","Maths24","Maths25","Maths27/Maths272")

class AccountVerificationTests(unittest.TestCase):
    def sample(self,text,enabled=True):
        im=Image.new("RGB",(448,327),"white");d=ImageDraw.Draw(im)
        d.text((133,258),text,fill="black")
        d.rectangle((318,292,371,313),outline=(0,120,215) if enabled else (160,160,160),width=2)
        return im
    def test_reset_unknown_and_minimal_delta(self):
        self.assertEqual(p.navigation(None,"Maths24",ACCOUNTS),("home",3))
        self.assertEqual(p.navigation("Maths27/Maths272","Maths24",ACCOUNTS),("delta",-2))
        self.assertEqual(p.navigation("Maths24","Maths24",ACCOUNTS),("delta",0))
    def test_exact_normalization(self):
        self.assertEqual(p.account_from_text("Maths27\\Maths272",ACCOUNTS),"Maths27/Maths272")
        self.assertEqual(p.account_from_text("Maths24",ACCOUNTS),"Maths24")
        self.assertIsNone(p.account_from_text("Maths 2",ACCOUNTS))
        self.assertIsNone(p.account_from_text("Maths24 Maths25",ACCOUNTS))
    def test_cached_fingerprint_not_confused_with_other_account(self):
        a=self.sample("Maths24");b=self.sample("Maths25")
        cache={p.fingerprint(a):"Maths24"}
        self.assertEqual(p.cached_account(a,cache,ACCOUNTS),"Maths24")
        self.assertIsNone(p.cached_account(b,cache,ACCOUNTS))
    def test_shared_radio_required(self):
        im=self.sample("Maths24"); d=ImageDraw.Draw(im);d.ellipse((25,237,32,244),fill=(0,100,220))
        self.assertTrue(p.shared_selected(im))
        d.ellipse((25,214,32,221),fill=(0,100,220))
        self.assertFalse(p.shared_selected(im))
    def test_enabled_outline(self):
        self.assertTrue(p.enabled_outline(self.sample("Maths24")))
        self.assertFalse(p.enabled_outline(self.sample("Maths24",False)))

if __name__=="__main__":unittest.main()

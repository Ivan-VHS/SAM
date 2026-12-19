import importlib.util, unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
S=importlib.util.spec_from_file_location("validator",ROOT/"tools"/"verify_ecosystem_contracts.py"); M=importlib.util.module_from_spec(S); S.loader.exec_module(M)
class ContractTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls): cls.manifest=M.validate_manifest(M.load(M.MANIFEST)); cls.receipt=M.load(M.RECEIPT)
 def test_valid_receipt(self): self.assertEqual(M.validate_receipt(self.receipt,self.manifest),self.receipt)
 def test_foreign_producer(self):
  x=dict(self.receipt); x["producer"]={"id":"foreign","version":"0"}
  with self.assertRaises(M.ContractError): M.validate_receipt(x,self.manifest)
 def test_undeclared_contract(self):
  x=dict(self.receipt); x["contractId"]="org.ivanvhs.unknown/1.0"
  with self.assertRaises(M.ContractError): M.validate_receipt(x,self.manifest)
 def test_timezone(self):
  x=dict(self.receipt); x["createdAt"]="2026-12-19T00:00:00"
  with self.assertRaises(M.ContractError): M.validate_receipt(x,self.manifest)
 def test_payload_tampering(self):
  x=dict(self.receipt); x["payload"]=dict(self.receipt["payload"]); x["payload"]["tampered"]=True
  with self.assertRaises(M.ContractError): M.validate_receipt(x,self.manifest)
 def test_integrity_required(self):
  x=dict(self.receipt); x.pop("integrity")
  with self.assertRaises(M.ContractError): M.validate_receipt(x,self.manifest)
if __name__=="__main__": unittest.main()

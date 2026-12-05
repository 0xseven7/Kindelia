import copy,unittest
from session import validate
class Profiles(unittest.TestCase):
 def setUp(self):self.p=dict(kind='local',start=100,level=21,http_port=18420,p2p_port=18421,data='runtime/test/chain',wallet='runtime/test/wallet.key',peers=[])
 def test_local(self):validate(self.p)
 def test_missing_network(self):
  del self.p['start']
  with self.assertRaises(ValueError):validate(self.p)
 def test_escape(self):
  self.p['data']='../unrelated'
  with self.assertRaises(ValueError):validate(self.p)
 def test_bad_peer(self):
  self.p['peers']=['127.0.0.1:42000;touch bad']
  with self.assertRaises(ValueError):validate(self.p)
 def test_port(self):
  self.p['http_port']=99999
  with self.assertRaises(ValueError):validate(self.p)
 def test_public_unverified(self):
  self.p['kind']='public'
  with self.assertRaises(ValueError):validate(self.p,'100:21')
 def test_public_requires_exact_ack(self):
  self.p.update(kind='public',launch_verified=True,source='https://github.com/kindelia/Kindelia/blob/main/README.md',client_commit='a'*40,peers=['test.invalid:42000'])
  with self.assertRaises(ValueError):validate(self.p)
 def test_public_wrong_client(self):
  self.p.update(kind='public',launch_verified=True,source='https://github.com/kindelia/Kindelia/blob/main/README.md',client_commit='a'*40,peers=['test.invalid:42000'])
  with self.assertRaises(ValueError):validate(self.p,'100:21')
if __name__=='__main__':unittest.main()

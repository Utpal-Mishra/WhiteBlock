import importlib.util
import unittest
from unittest.mock import AsyncMock, patch

@unittest.skipUnless(importlib.util.find_spec("mcp"), "optional MCP dependency")
class BrowserApiTests(unittest.TestCase):
    def setUp(self):
        from fastapi.testclient import TestClient
        from api.assistant_web import app
        self.client=TestClient(app,base_url="http://localhost:8081")
        self.body={"query":"parking","latitude":51.9,"longitude":-8.47,"duration":60,"region":"cork"}
        self.origin={"Origin":"http://localhost:8081"}

    def test_static_and_security(self):
        response=self.client.get("/")
        self.assertEqual(response.status_code,200)
        self.assertIn("WHITEBLOCK",response.text)
        self.assertEqual(response.headers["cache-control"],"no-store")
        self.assertEqual(self.client.post("/ask",json=self.body).status_code,403)
        self.assertEqual(self.client.post("/ask",json=self.body,headers={"Origin":"https://example.org"}).status_code,403)

    def test_ask_and_failure(self):
        with patch("api.assistant_web.run_assistant",new=AsyncMock(return_value={"inventory_count":0,"recommendations":[]})) as mock:
            response=self.client.post("/ask",json=self.body,headers=self.origin)
            self.assertEqual(response.status_code,200)
            self.assertEqual(mock.call_args.kwargs["region"],"cork")
        with patch("api.assistant_web.run_assistant",new=AsyncMock(side_effect=RuntimeError("postgresql://secret"))):
            response=self.client.post("/ask",json=self.body,headers=self.origin)
            self.assertEqual(response.status_code,503)
            self.assertNotIn("secret",response.text)
        self.assertEqual(self.client.post("/ask",json={**self.body,"arrival":"2027-01-01T10:00:00"},headers=self.origin).status_code,422)

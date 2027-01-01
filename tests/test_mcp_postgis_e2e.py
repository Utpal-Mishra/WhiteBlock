"""Integration with isolated CI PostGIS; never runs against a regular database."""
import importlib.util
import os
import unittest

@unittest.skipUnless(os.getenv("WHITEBLOCK_TEST_DB")=="1" and importlib.util.find_spec("mcp") and importlib.util.find_spec("psycopg"), "isolated PostGIS MCP integration only")
class DatabaseMCPTests(unittest.IsolatedAsyncioTestCase):
    async def test_real_db_and_protocol(self):
        import psycopg
        from api.mcp_assistant import run_assistant
        from api.knowledge import ingest
        database=os.environ["DATABASE_URL"]
        parking_id="WB-PARK-CI-MCP-001"
        with psycopg.connect(database,autocommit=True) as conn:
            try:
                conn.execute("""INSERT INTO parking_location(parking_id,name,geom,parking_type,access_type,lifecycle_status,maximum_stay_minutes)
                    VALUES(%s,'Synthetic CI fixture',ST_SetSRID(ST_MakePoint(-8.4756,51.8985),4326),'surface','public','verified',120)""",(parking_id,))
                conn.execute("""INSERT INTO parking_evidence(parking_id,field_name,source_type,source_key,source_url,source_timestamp,truth_state)
                    VALUES(%s,'maximum_stay_minutes','official','synthetic-ci','https://example.org/fixture',now(),'observed')""",(parking_id,))
                result=await run_assistant("parking maximum stay",180,51.8985,-8.4756,[],region="cork")
                asset=next(x for x in result["assessments"] if x["parking_id"]==parking_id)
                self.assertEqual(asset["status"],"excluded")
                self.assertEqual(len(result["parking_evidence"][parking_id]),4)
                self.assertTrue(result["internal_context"])
                self.assertEqual(result["recommendations"],[])
            finally:
                conn.execute("DELETE FROM parking_location WHERE parking_id=%s",(parking_id,))

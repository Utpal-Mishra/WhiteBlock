"""Local stdio MCP adapter. Run with python -m api.mcp_server."""
from mcp.server.fastmcp import FastMCP
from pydantic import Field
from typing import Annotated, Literal
from api.app import nearby_parking, parking_evidence_context

mcp = FastMCP("WHITEBLOCK")

@mcp.tool()
def search_parking(
    latitude: Annotated[float, Field(ge=-90, le=90)],
    longitude: Annotated[float, Field(ge=-180, le=180)],
    radius_km: Annotated[float, Field(ge=0.1, le=25)] = 5,
    limit: Annotated[int, Field(ge=1, le=50)] = 8,
) -> dict:
    """Retrieve nearby inventory, not guaranteed availability or legal permission."""
    result = nearby_parking(lat=latitude, lng=longitude, radius_km=radius_km,
                            limit=limit, include_restricted=False)
    return {
        "inventory": result.model_dump(mode="json"),
        "notice": "Inventory is not a reservation or confirmation of parking eligibility.",
    }

@mcp.tool()
def get_parking_evidence(
    parking_id: Annotated[str, Field(min_length=1, max_length=200)],
    field: Literal["access_type", "maximum_stay_minutes", "opening_hours_raw",
                   "pricing_raw", "height_restriction_raw", "accessible_spaces", "ev_spaces"],
) -> dict:
    """Retrieve bounded source metadata for one parking restriction field."""
    return parking_evidence_context(parking_id, field)

if __name__ == "__main__":
    mcp.run(transport="stdio")

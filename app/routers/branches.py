import json
import os
from fastapi import APIRouter, Depends, HTTPException, Query
from app.deps import get_current_user
from app.models import User

router = APIRouter()
DATA_FILE = os.path.join(os.path.dirname(__file__), "../../data/data.json")


def load_data() -> dict:
    if not os.path.exists(DATA_FILE):
        return {"branches": [], "total": 0, "updated_at": ""}
    with open(DATA_FILE, encoding="utf-8") as f:
        return json.load(f)


@router.get("")
def get_branches(
    search: str = Query(default="", description="Search by FH ID or name"),
    province: str = Query(default=""),
    type_simple: str = Query(default=""),
    region: str = Query(default=""),
    bd: str = Query(default=""),
    status: str = Query(default=""),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=200),
    _: User = Depends(get_current_user),
):
    data = load_data()
    branches = data.get("branches", [])

    # Filter
    if search:
        q = search.lower()
        branches = [b for b in branches if q in (b.get("fh_id") or "").lower()
                    or q in (b.get("name") or "").lower()]
    if province:
        branches = [b for b in branches if b.get("province") == province]
    if type_simple:
        branches = [b for b in branches if b.get("type_simple") == type_simple]
    if region:
        branches = [b for b in branches if b.get("region") == region]
    if bd:
        branches = [b for b in branches if b.get("bd") == bd]
    if status:
        branches = [b for b in branches if b.get("status") == status]

    total = len(branches)
    start = (page - 1) * page_size
    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "updated_at": data.get("updated_at", ""),
        "branches": branches[start: start + page_size],
    }


@router.get("/meta")
def get_meta(_: User = Depends(get_current_user)):
    """Return filter options and stats."""
    data = load_data()
    branches = data.get("branches", [])

    def unique(key):
        return sorted({b.get(key, "") for b in branches if b.get(key) and b.get(key) not in (key,)})

    statuses = {b.get("status", ""): 0 for b in branches}
    for b in branches:
        statuses[b.get("status", "")] = statuses.get(b.get("status", ""), 0) + 1

    types = {}
    for b in branches:
        t = b.get("type_simple", "")
        if t:
            types[t] = types.get(t, 0) + 1

    return {
        "total": len(branches),
        "updated_at": data.get("updated_at", ""),
        "statuses": statuses,
        "types": types,
        "provinces": unique("province"),
        "regions": unique("region"),
        "bds": unique("bd"),
    }


@router.get("/{fh_id}")
def get_branch(fh_id: str, _: User = Depends(get_current_user)):
    data = load_data()
    for b in data.get("branches", []):
        if b.get("fh_id") == fh_id:
            return b
    raise HTTPException(status_code=404, detail="Branch not found")

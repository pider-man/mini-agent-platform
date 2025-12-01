from fastapi import Header, HTTPException

def get_tenant_id(x_tenant_id: str = Header(..., alias="x-tenant-id")):
    if not x_tenant_id:
        raise HTTPException(status_code=400, detail="x-tenant-id header is required")
    return x_tenant_id

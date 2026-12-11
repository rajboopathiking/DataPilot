# import pandas as pd
# import pydataui as pdu

# from db.session import check_connection


# # --------------------------------------------------
# # 2. PyDataUI configuration
# # --------------------------------------------------

# pdu.set_page_config(
#     title="DataPilot AI",
#     layout="wide",
#     theme="violet",
#     offline=True
# )


# # --------------------------------------------------
# # 3. Sample document dataset
# # --------------------------------------------------

# df = pd.DataFrame({
#     "Document": [
#         "Report.pdf",
#         "Invoice.pdf",
#         "Guide.pdf"
#     ],
#     "Status": [
#         "Completed",
#         "Pending",
#         "Completed"
#     ],
#     "Pages": [
#         20,
#         10,
#         35
#     ]
# })



# # --------------------------------------------------
# # 4. Register browser-side dataset
# # --------------------------------------------------

# dataset = pdu.client_dataset(
#     "documents",
#     data=df
# )


# # --------------------------------------------------
# # 5. Dashboard page
# # --------------------------------------------------

# @pdu.page("/")
# def dashboard():

#     with pdu.sidebar():
#         pdu.subheader("Data AI")

#     pdu.title("DataPilot AI")
#     pdu.subheader("Document Dashboard")

#     # Embed dataset in the page
#     dataset

#     # -----------------------------
#     # Metrics
#     # -----------------------------

#     col1, col2, col3 = pdu.columns(3)

#     with col1:
#         pdu.metric(
#             label="Total Documents",
#             value=len(df)
#         )

#     with col2:
#         pdu.metric(
#             label="Total Pages",
#             value=int(df["Pages"].sum())
#         )

#     with col3:
#         completed = len(
#             df[df["Status"] == "Completed"]
#         )

#         pdu.metric(
#             label="Completed Documents",
#             value=completed
#         )

#     # -----------------------------
#     # Document table
#     # -----------------------------

#     pdu.subheader("Documents")

#     pdu.dataframe(
#         df
#     )


# # --------------------------------------------------
# # 6. Start application
# # --------------------------------------------------

# if __name__ == "__main__":
#     pdu.run(
#         port=8000,
#         share=False
#     )

from contextlib import asynccontextmanager
from fastapi.responses import JSONResponse, RedirectResponse
from fastapi_limiter.depends import RateLimiter
from fastapi import FastAPI, Depends, HTTPException, status, Request,Response

from slowapi import (
    _rate_limit_exceeded_handler,
)
from slowapi import Limiter
from slowapi.util import get_remote_address

redis_url="redis://:MyStrongPass123@3.25.88.200:6379/0"

limiter = Limiter(
    key_func=get_remote_address,
    storage_uri=redis_url,
    headers_enabled=True,
    key_prefix="data pilot"
)

from slowapi.errors import RateLimitExceeded

app = FastAPI(title="DataPilot", swagger_ui_parameters={"filter": True})

app.state.limiter = limiter

app.add_exception_handler(
    RateLimitExceeded,
    _rate_limit_exceeded_handler,
)


@app.get("/")
async def root():
    return RedirectResponse(url="/docs")

db = {
    "username": "raj",
    "password": "12345"
}

from pydantic import BaseModel

class User(BaseModel):
    username: str
    password: str

@app.post("/check")
@limiter.limit("20/minute")
async def check_user(user: User, request: Request,response: Response):
    if db["username"] == user.username and db["password"] == user.password:
        return {
            "status": "authenticated"
        }
    else:
        raise HTTPException(status_code=401, detail="Not authenticated")
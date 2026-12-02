import pandas as pd
import pydataui as pdu

from db.session import check_connection


# --------------------------------------------------
# 2. PyDataUI configuration
# --------------------------------------------------

pdu.set_page_config(
    title="DataPilot AI",
    layout="wide",
    theme="violet",
    offline=True
)


# --------------------------------------------------
# 3. Sample document dataset
# --------------------------------------------------

df = pd.DataFrame({
    "Document": [
        "Report.pdf",
        "Invoice.pdf",
        "Guide.pdf"
    ],
    "Status": [
        "Completed",
        "Pending",
        "Completed"
    ],
    "Pages": [
        20,
        10,
        35
    ]
})



# --------------------------------------------------
# 4. Register browser-side dataset
# --------------------------------------------------

dataset = pdu.client_dataset(
    "documents",
    data=df
)


# --------------------------------------------------
# 5. Dashboard page
# --------------------------------------------------

@pdu.page("/")
def dashboard():

    with pdu.sidebar():
        pdu.subheader("Data AI")

    pdu.title("DataPilot AI")
    pdu.subheader("Document Dashboard")

    # Embed dataset in the page
    dataset

    # -----------------------------
    # Metrics
    # -----------------------------

    col1, col2, col3 = pdu.columns(3)

    with col1:
        pdu.metric(
            label="Total Documents",
            value=len(df)
        )

    with col2:
        pdu.metric(
            label="Total Pages",
            value=int(df["Pages"].sum())
        )

    with col3:
        completed = len(
            df[df["Status"] == "Completed"]
        )

        pdu.metric(
            label="Completed Documents",
            value=completed
        )

    # -----------------------------
    # Document table
    # -----------------------------

    pdu.subheader("Documents")

    pdu.dataframe(
        df
    )


# --------------------------------------------------
# 6. Start application
# --------------------------------------------------

if __name__ == "__main__":
    pdu.run(
        port=8000,
        share=False
    )

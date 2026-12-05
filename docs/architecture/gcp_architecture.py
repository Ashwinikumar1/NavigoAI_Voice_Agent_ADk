"""NaviGo AI — Google Cloud reference deployment architecture.

The repository runs locally (Python WebSocket server + static HTML client).
This diagram shows the REFERENCE deployment on Google Cloud; it is not a claim
that the project is currently deployed this way.

Render from the repo root:
    python docs/architecture/gcp_architecture.py
"""

from diagrams import Cluster, Diagram, Edge
from diagrams.gcp.api import Endpoints
from diagrams.gcp.compute import Run
from diagrams.gcp.devtools import Build, ContainerRegistry
from diagrams.gcp.ml import VertexAI
from diagrams.gcp.network import LoadBalancing
from diagrams.gcp.operations import Logging, Monitoring
from diagrams.gcp.security import Iam, SecretManager
from diagrams.gcp.storage import GCS
from diagrams.onprem.client import User
from diagrams.onprem.network import Internet
from diagrams.programming.language import Nodejs, Python

graph_attr = {"fontsize": "20", "bgcolor": "white", "pad": "0.5"}

with Diagram(
    "NaviGo AI — Google Cloud Architecture (Reference Deployment)",
    filename="docs/architecture/gcp_architecture",
    outformat="png",
    show=False,
    direction="LR",
    graph_attr=graph_attr,
):
    user = User("Traveller\n(browser mic + speaker)")

    with Cluster("Google Cloud Project"):
        with Cluster("Edge & Frontend"):
            lb = LoadBalancing("HTTPS LB\n(WSS, IAP / auth)")
            web = GCS("Static client\ninterface.html + JS")

        with Cluster("Agent Runtime — Cloud Run"):
            run = Run("streaming_service\n(WebSocket :8080)")
            adk = Python("ADK Runner.run_live\nBIDI + LiveRequestQueue")
            mcp = Nodejs("Google Maps MCP\nserver (npx, stdio)")

        with Cluster("AI"):
            gemini = VertexAI("Gemini Live API\nnative-audio model")

        with Cluster("Security"):
            secrets = SecretManager("Secret Manager\nMaps / API keys")
            iam = Iam("Runtime\nservice account")

        with Cluster("CI/CD & Ops"):
            build = Build("Cloud Build")
            registry = ContainerRegistry("Artifact Registry")
            logs = Logging("Cloud Logging")
            mon = Monitoring("Cloud Monitoring")

    maps = Endpoints("Google Maps\nPlatform APIs")
    search = Internet("Google Search\ngrounding")

    user >> Edge(label="loads UI") >> web
    user >> Edge(label="WSS: PCM16 16 kHz audio /\nJPEG frames", color="darkgreen") >> lb >> run
    run >> adk
    adk - Edge(label="bidi audio stream", color="blue", forward=True, reverse=True) - gemini
    gemini >> Edge(label="google_search tool", style="dashed") >> search
    adk >> Edge(label="MCPToolset") >> mcp >> maps

    secrets >> Edge(style="dotted") >> run
    iam >> Edge(style="dotted") >> run
    build >> registry >> Edge(xlabel="deploy") >> run
    run >> Edge(style="dotted") >> logs
    run >> Edge(style="dotted") >> mon

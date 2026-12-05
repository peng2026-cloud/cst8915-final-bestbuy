"""Architecture diagram for the README -> docs/architecture.drawio and docs/architecture.png (draw.io desktop)."""
import os
import shutil
import sys
from xml.sax.saxutils import escape

sys.path.insert(0, r"C:\Users\40270\Desktop\workspace\cloud\courses\cloud-solutions-architecture-cst8912\presentation\source")
import drawio_lib as L  # noqa: E402
from drawio_lib import FONT, add, icon, text  # noqa: E402

DOCS = os.path.dirname(os.path.abspath(__file__))
L.HERE = os.path.join(DOCS, "src")
os.makedirs(L.HERE, exist_ok=True)
os.makedirs(os.path.join(DOCS, "figures"), exist_ok=True)

GROUP = ("rounded=1;arcSize=2;whiteSpace=wrap;html=1;fillColor=none;strokeColor=#999999;dashed=1;"
         "dashPattern=6 4;strokeWidth=1.5;verticalAlign=top;align=left;spacingLeft=10;spacingTop=4;fontStyle=1;"
         f"fontSize=16;fontFamily={FONT};fontColor=#0078D4;")
AZURE = GROUP.replace("strokeColor=#999999", "strokeColor=#0078D4")
AKS = GROUP.replace("strokeColor=#999999", "strokeColor=#326CE5").replace("fontColor=#0078D4", "fontColor=#326CE5")
POD = ("rounded=1;whiteSpace=wrap;html=1;fillColor=#FFFFFF;strokeColor=#326CE5;strokeWidth=2;"
       f"fontSize=15;fontFamily={FONT};fontColor=#222222;fontStyle=1;")
EXT = POD.replace("strokeColor=#326CE5", "strokeColor=#666666")
CICD = "#6B2FBA"
QUOTE = {'"': "&quot;"}


def frame(t):
    return (f"<span style='display:inline-block;border:2.5px solid #F2A900;border-radius:5px;padding:3px 10px;"
            f"background:#F5F5F5;line-height:1.3;font-weight:normal;'>{t}</span>")


def num(n, label):
    circles = "&nbsp;".join(
        "<span style='display:inline-block;width:22px;height:22px;line-height:22px;border-radius:50%;"
        f"background:#107C10;color:#FFFFFF;font-weight:bold;text-align:center;'>{k}</span>"
        for k in (n if isinstance(n, tuple) else (n,)))
    return (f"<span style='display:inline-flex;flex-direction:column;align-items:center;'>"
            f"<span style='height:26px;'>{circles}</span>{frame(label)}"
            f"<span style='display:inline-block;height:26px;'></span></span>")


def edge(src, dst, label="", exit=None, entry=None, points=None, color="#333333", at=0, dashed=False):
    i = L.nid()
    style = (f"edgeStyle=orthogonalEdgeStyle;rounded=1;html=1;endArrow=block;endFill=1;strokeWidth=2;"
             f"strokeColor={color};fontSize=14;fontFamily={FONT};fontColor=#000000;labelBackgroundColor=none;"
             f"{'dashed=1;' if dashed else ''}")
    if exit:
        style += f"exitX={exit[0]};exitY={exit[1]};exitDx=0;exitDy=0;"
    if entry:
        style += f"entryX={entry[0]};entryY={entry[1]};entryDx=0;entryDy=0;"
    pts = ""
    if points:
        pts = '<Array as="points">' + "".join(f'<mxPoint x="{px}" y="{py}"/>' for px, py in points) + "</Array>"
    L.cells.append(
        f'<mxCell id="{i}" value="{escape(label, QUOTE)}" style="{style}" edge="1" parent="1" source="{src}" target="{dst}">'
        f'<mxGeometry relative="1" x="{at}" as="geometry">{pts}</mxGeometry></mxCell>')


def legend_line(x, y, label, color="#333333", w=300, dashed=False):
    i = L.nid()
    L.cells.append(
        f'<mxCell id="{i}" value="" style="html=1;endArrow=block;endFill=1;strokeWidth=2;strokeColor={color};{"dashed=1;" if dashed else ""}" '
        f'edge="1" parent="1"><mxGeometry relative="1" as="geometry"><mxPoint x="{x}" y="{y}" as="sourcePoint"/>'
        f'<mxPoint x="{x + 50}" y="{y}" as="targetPoint"/></mxGeometry></mxCell>')
    text(label, x + 60, y - 12, w, 24, size=13, align="left")


def pod(name, x, y):
    return add(name, POD, x, y, 170, 50)


W, H = 1830, 975

# Top row: delivery (outside Azure)
dev = icon("identity/Users", "<b>Developer</b>", 70, -40, lh=24)
gha = add("GitHub Actions", EXT, 480, -33, 170, 50)
hub = add("Docker Hub", EXT, 1060, -33, 170, 50)

# Azure and the AKS cluster: column L = ai-service, M = store-front, product, store-admin, R = order side
group_azure = add("Microsoft Azure", AZURE, 230, 170, 1560, 760)
AKS_X, AKS_W = 260, 1080
aks = add("AKS cluster", AKS, AKS_X, 210, AKS_W, 600)

ai = add("ai-service", POD, 470, 450, 150, 50)
front = pod("store-front", 790, 320)
product = pod("product-service", 790, 450)
admin = pod("store-admin", 790, 580)
vcust = pod("virtual-customer", 1130, 230)
order = pod("order-service", 1130, 320)
make = pod("makeline-service", 1130, 580)
vwork = pod("virtual-worker", 1130, 720)

sb = icon("integration/Service_Bus", "<b>Service Bus</b><br>queue orders", 1490, 313, pos="right", lw=200)
cosmos = icon("databases/Azure_Cosmos_DB", "<b>Cosmos DB</b><br>orderdb, orders", 1490, 573, pos="right", lw=200)
adx = icon("databases/Azure_Data_Explorer_Clusters", "<b>Data Explorer</b><br>free cluster", 1490, 840, pos="right", lw=200)

# People on the left, OpenAI (api.openai.com, not Azure) outside Azure
customer = icon("identity/Users", "<b>Customer</b>", 70, 313, lh=24)
openai = add("OpenAI API", EXT, 20, 450, 140, 50)
employee = icon("identity/Users", "<b>Employee</b>", 70, 573, lh=24)
manager = icon("identity/Users", "<b>Store manager</b>", 70, 840, lh=24, lw=140)

# Order flow
edge(customer, front, entry=(0, 0.5))
edge(employee, admin, entry=(0, 0.5))
edge(front, order, num(1, "POST /order"), exit=(1, 0.5), entry=(0, 0.5))
edge(vcust, order, exit=(0.5, 1), entry=(0.5, 0))
edge(order, sb, num(2, "AMQP send"), exit=(1, 0.5), entry=(0, 0.5), at=0.3)
edge(sb, make, num(3, "AMQP receive"), dashed=True, exit=(0.5, 1), entry=(0.8, 0), points=[(1522, 540), (1266, 540)], at=-0.65)
edge(make, cosmos, num((4, 7), "CreateItem<br>PatchItem"), exit=(1, 0.7), entry=(0, 0.66), at=0.3)
edge(admin, make, num(6, "PUT /order"), exit=(1, 0.5), entry=(0, 0.5))
edge(make, admin, num(5, "GET /order/fetch"), exit=(0.2, 1), entry=(0.8, 1), points=[(1164, 688), (926, 688)], dashed=True)
edge(vwork, make, exit=(0.5, 0), entry=(0.5, 1))

# Products and AI text: store-admin calls product-service, which forwards AI requests to ai-service
edge(product, front, frame("GET /products"), exit=(0.5, 0), entry=(0.5, 1), dashed=True)
edge(admin, product, frame("POST, PUT /product<br>POST /ai/generate"), exit=(0.5, 0), entry=(0.5, 1))
edge(product, ai, frame("POST /generate"), exit=(0, 0.5), entry=(1, 0.5))
edge(ai, openai, frame("POST /chat/completions"), exit=(0, 0.5), entry=(1, 0.5), at=-0.32)

# Analytics
edge(cosmos, adx, num(8, ".set-or-replace"), exit=(0.5, 1), entry=(0.5, 0), at=0.1)
edge(adx, manager, num(9, "KQL query"), exit=(0, 0.5), entry=(1, 0.5), dashed=True, at=-0.55)

# Delivery flow
edge(dev, gha, num(10, "git push"), exit=(1, 0.5), entry=(0, 0.5), color=CICD)
edge(gha, hub, num(11, "docker push"), exit=(1, 0.5), entry=(0, 0.5), color=CICD)
edge(gha, aks, num(12, "kubectl set image"), exit=(0.5, 1), entry=(round((565 - AKS_X) / AKS_W, 4), 0), color=CICD, at=-0.2)
edge(hub, aks, num(13, "image pull"), exit=(0.5, 1), entry=(round((1145 - AKS_X) / AKS_W, 4), 0), color=CICD, dashed=True, at=-0.2)

# Legend
text("<b>Legend</b>", 30, 945, 80, 24, size=14, align="left")
legend_line(110, 957, "push: the sender makes the call", w=230)
legend_line(440, 957, "pull: the receiver makes the call", dashed=True, w=240)
legend_line(780, 957, "steps 10 to 13: developer", color=CICD, w=200)
text("Arrows point the way the data moves.", 1250, 945, 300, 24, size=13, align="left")

L.save("architecture", W, H)
shutil.move(os.path.join(DOCS, "figures", "architecture.png"), os.path.join(DOCS, "architecture.png"))
os.rmdir(os.path.join(DOCS, "figures"))
print("done")

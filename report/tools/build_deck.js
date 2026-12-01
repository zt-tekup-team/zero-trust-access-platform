// Builds report/Zero-Trust-Access-Platform-Presentation.pptx (16:9, speaker notes on every slide)
// Run from a folder with pptxgenjs installed: node build_deck.js <repo root>
const path = require("path");
const fs = require("fs");
const pptxgen = require("pptxgenjs");

const ROOT = process.argv[2];
const IC = (n) => path.join(ROOT, "report", "diagrams", "icons", n + ".png");
const DG = (n) => path.join(ROOT, "report", "diagrams", n + ".png");
const EV = (n) => path.join(ROOT, "evidence", n);

const C = {
  dark: "0E1A24", dark2: "16293A", ink: "1B2733", muted: "5B6B7A", line: "D5DDE5", light: "F4F7F9",
  teal: "0F7C80", tealL: "E6F4F4", blue: "2563A8", blueL: "EAF1FA", green: "2F7D32", greenL: "ECF6EC",
  orange: "C26A12", orangeL: "FDF3E8", red: "B3261E", redL: "FBEAEA", white: "FFFFFF", mint: "5FD3C6",
};
const HF = "Calibri", BF = "Calibri";

const pres = new pptxgen();
pres.layout = "LAYOUT_16x9"; // 10 x 5.625 in
pres.title = "Zero Trust Access Platform";
pres.company = "TEK-UP";
pres.theme = { headFontFace: HF, bodyFontFace: BF };

pres.defineSlideMaster({
  title: "CONTENT",
  background: { color: C.white },
  objects: [
    { text: { text: "Zero Trust Access Platform  |  TEK-UP", options: { x: 0.5, y: 5.28, w: 6, h: 0.25, fontSize: 9, color: "8A97A3", fontFace: BF } } },
  ],
  slideNumber: { x: 9.0, y: 5.28, w: 0.5, h: 0.25, fontSize: 9, color: "8A97A3", fontFace: BF, align: "right" },
});
pres.defineSlideMaster({ title: "DARK", background: { color: C.dark } });

function title(s, t, sub) {
  s.addText(t, { x: 0.5, y: 0.28, w: 9, h: 0.6, fontSize: 28, bold: true, color: C.ink, fontFace: HF, margin: 0, isTextBox: true });
  if (sub) s.addText(sub, { x: 0.5, y: 0.86, w: 9, h: 0.35, fontSize: 14, color: C.muted, fontFace: BF, margin: 0, isTextBox: true });
}
function img(s, file, x, y, w, h, opts = {}) {
  s.addImage({ path: file, x, y, w, h, ...opts });
}
function fitImg(s, file, x, y, maxW, maxH) {
  const b = fs.readFileSync(file);
  const iw = b.readUInt32BE(16), ih = b.readUInt32BE(20);
  let w = maxW, h = (maxW * ih) / iw;
  if (h > maxH) { h = maxH; w = (maxH * iw) / ih; }
  s.addImage({ path: file, x: x + (maxW - w) / 2, y: y + (maxH - h) / 2, w, h });
}
function card(s, x, y, w, h, fill, stroke) {
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, fill: { color: fill }, line: { color: stroke || fill, width: 1 }, rectRadius: 0.08 });
}
function text(s, t, x, y, w, h, o = {}) {
  s.addText(t, { x, y, w, h, fontFace: BF, fontSize: 14, color: C.ink, margin: 0, valign: "top", isTextBox: true, ...o });
}
function bullets(s, items, x, y, w, h, size = 14) {
  s.addText(items.map((t, i) => ({ text: t, options: { bullet: true, breakLine: i < items.length - 1 } })),
    { x, y, w, h, fontFace: BF, fontSize: size, color: C.ink, paraSpaceAfter: 6, valign: "top", margin: 0, isTextBox: true });
}
function speaker(s, who, notes) { s.addNotes(`[${who}]\n${notes}`); }

// 1. Title
{
  const s = pres.addSlide({ masterName: "DARK" });
  ["keycloak", "openziti", "wazuh", "opa", "stepca", "osquery"].forEach((n, i) => {
    s.addShape(pres.shapes.OVAL, { x: 0.6 + i * 0.72, y: 0.7, w: 0.58, h: 0.58, fill: { color: C.white } });
    img(s, IC(n), 0.67 + i * 0.72, 0.77, 0.44, 0.44);
  });
  text(s, "Zero Trust Access Platform", 0.6, 1.65, 8.8, 0.9, { fontSize: 40, bold: true, color: C.white, fontFace: HF });
  text(s, "Every access checked for identity, device and health. Attacks detected and access revoked automatically, in seconds.", 0.6, 2.55, 8.2, 0.8, { fontSize: 18, color: C.mint });
  text(s, [
    { text: "Jesser", options: { bold: true, color: C.white } }, { text: "  Part 1: identity", options: { color: "AFC2CF", breakLine: true } },
    { text: "Yassine", options: { bold: true, color: C.white } }, { text: "  Part 2: network and policy", options: { color: "AFC2CF", breakLine: true } },
    { text: "Youssef", options: { bold: true, color: C.white } }, { text: "  Part 3: monitoring, response and integration", options: { color: "AFC2CF" } },
  ], 0.6, 3.75, 6, 1.0, { fontSize: 14, paraSpaceAfter: 4 });
  text(s, "TEK-UP  |  Integrated security project  |  2026-2027", 0.6, 5.0, 8, 0.3, { fontSize: 11, color: "7F93A3" });
  speaker(s, "Youssef, 0:45", "Good morning. We are Jesser, Yassine and Youssef. Our project is a Zero Trust access platform: a company's internal apps are reachable only by the right person, on an enrolled and healthy device, and attacks are blocked automatically. Everything runs on our own three PCs with free, open-source tools. Jesser built identity, Yassine the network and policy layer, and I built monitoring, the automatic response and the integration. Jesser will start with the problem we solve.");
}

// 2. Problem
{
  const s = pres.addSlide({ masterName: "CONTENT" });
  title(s, "The problem: a trusted inside", "Classic networks guard the edge; once inside, an attacker reaches everything");
  const items = [
    ["Stolen password", "Phishing or reuse: the attacker logs in as a real employee", C.red, C.redL],
    ["Infected laptop", "Malware turns off the firewall and uses the laptop as a pivot", C.orange, C.orangeL],
    ["Lateral movement", "From one machine to databases and admin consoles", C.blue, C.blueL],
  ];
  items.forEach(([h, d, c, f], i) => {
    const x = 0.5 + i * 3.05;
    card(s, x, 1.5, 2.85, 2.2, f);
    s.addShape(pres.shapes.OVAL, { x: x + 0.25, y: 1.75, w: 0.5, h: 0.5, fill: { color: c } });
    text(s, String(i + 1), x + 0.25, 1.75, 0.5, 0.5, { fontSize: 18, bold: true, color: C.white, align: "center", valign: "middle" });
    text(s, h, x + 0.25, 2.4, 2.4, 0.4, { fontSize: 18, bold: true, color: c });
    text(s, d, x + 0.25, 2.85, 2.4, 0.8, { fontSize: 13, color: C.ink });
  });
  card(s, 0.5, 4.0, 9, 0.95, C.light);
  text(s, [{ text: "In all three cases the attacker is already \"inside\". ", options: { bold: true } },
    { text: "A perimeter firewall or VPN no longer protects the apps, because the apps trust the network location." }], 0.75, 4.15, 8.5, 0.7, { fontSize: 14 });
  speaker(s, "Jesser, 1:00", "Most companies still trust their internal network. Three situations break that model: a stolen password, an infected laptop, and an attacker moving sideways to databases. In each case the attacker is already inside, so the firewall at the edge does nothing. Our goal was to remove that trust. Yassine will explain how Zero Trust does that.");
}

// 3. Zero Trust
{
  const s = pres.addSlide({ masterName: "CONTENT" });
  title(s, "Zero Trust: verify every request", "NIST SP 800-207: no implicit trust from network location");
  fitImg(s, DG("access-checks"), 0.4, 1.3, 9.2, 2.25);
  const pr = [["Never trust the network", "being inside gives nothing"], ["Verify every request", "identity + device + health"], ["Least privilege", "only the apps your group needs"], ["Assume breach", "detect, then revoke automatically"]];
  pr.forEach(([h, d], i) => {
    const x = 0.5 + i * 2.28;
    card(s, x, 3.8, 2.13, 1.2, C.tealL);
    text(s, h, x + 0.15, 3.92, 1.85, 0.5, { fontSize: 14, bold: true, color: C.teal });
    text(s, d, x + 0.15, 4.42, 1.85, 0.5, { fontSize: 12, color: C.ink });
  });
  speaker(s, "Yassine, 1:00", "Zero Trust, as NIST SP 800-207 defines it, means no request is trusted because of where it comes from. We check three things for every access: who you are, with Keycloak and MFA; which device you use, with an OpenZiti certificate; and whether that device is healthy, with osquery, Wazuh and OPA. All three must pass, and the health check is repeated every 30 seconds. The four principles at the bottom guided every design choice: never trust the network, verify every request, least privilege, and assume breach.");
}

// 4. What we protect
{
  const s = pres.addSlide({ masterName: "CONTENT" });
  title(s, "What we protect, and who gets what", "Three internal apps, three departments; no app code was changed");
  [["gitea", "Gitea", "source code", "gitea.ziti"], ["grafana", "Grafana", "dashboards", "grafana.ziti"], ["wikijs", "Wiki.js", "documentation", "wiki.ziti"]].forEach(([ic, n, d, z], i) => {
    const y = 1.45 + i * 1.12;
    card(s, 0.5, y, 3.6, 0.95, C.light);
    img(s, IC(ic), 0.7, y + 0.18, 0.6, 0.6);
    text(s, n, 1.5, y + 0.14, 2.4, 0.35, { fontSize: 17, bold: true });
    text(s, `${d}  |  ${z}`, 1.5, y + 0.52, 2.5, 0.3, { fontSize: 12, color: C.muted });
  });
  const hdr = { bold: true, color: C.white, fill: { color: C.teal }, align: "center", fontSize: 13 };
  const yes = (t) => ({ text: t, options: { color: C.green, bold: true, align: "center" } });
  const no = { text: "no access", options: { color: C.red, bold: true, align: "center" } };
  s.addTable([
    [{ text: "User (group)", options: { ...hdr, align: "left" } }, { text: "Gitea", options: hdr }, { text: "Grafana", options: hdr }, { text: "Wiki.js", options: hdr }],
    [{ text: "alice (admin)", options: { bold: true } }, yes("yes"), yes("Admin"), yes("yes")],
    [{ text: "bob (dev)", options: { bold: true } }, yes("yes"), yes("Editor"), yes("yes")],
    [{ text: "carol (rh)", options: { bold: true } }, no, yes("Viewer"), yes("yes")],
  ], { x: 4.5, y: 1.45, w: 5.0, colW: [1.7, 1.1, 1.1, 1.1], rowH: 0.5, fontFace: BF, fontSize: 13, color: C.ink, border: { type: "solid", color: C.line, pt: 0.75 }, valign: "middle" });
  card(s, 4.5, 3.75, 5.0, 1.15, C.tealL);
  text(s, [{ text: "Access rule  ", options: { bold: true, color: C.teal } },
    { text: "right person (password + phone code) AND enrolled device (Ziti certificate) AND healthy device (firewall, updates, encryption)" }], 4.7, 3.9, 4.6, 0.9, { fontSize: 13 });
  speaker(s, "Jesser, 1:00", "The company has three internal apps standing in for any business application: Gitea for code, Grafana for dashboards and Wiki.js for documentation. Three users represent three departments. Alice is admin, bob is a developer and carol is in HR. Carol has no access to the source code at all; in Grafana each user gets the role of their group. We changed no line of the apps: they are protected from the outside.");
}

// 5. Stack
{
  const s = pres.addSlide({ masterName: "CONTENT" });
  title(s, "Technology stack: free and open source", "Chosen for real-world use and for automation through APIs");
  const cols = [
    ["Part 1: identity", C.blue, C.blueL, [["keycloak", "Keycloak 26", "SSO (OIDC), MFA, groups, lockout"], ["gitea", "Gitea, Grafana, Wiki.js", "the protected apps"], ["postgresql", "PostgreSQL", "app databases, mTLS only"]]],
    ["Part 2: network and policy", C.teal, C.tealL, [["openziti", "OpenZiti 2.0", "dark services, device identity"], ["stepca", "step-ca", "private CA for mTLS"], ["opa", "Open Policy Agent", "compliance policy as code"]]],
    ["Part 3: monitoring and response", C.orange, C.orangeL, [["wazuh", "Wazuh 4.14", "SIEM, correlation, active response"], ["osquery", "osquery", "device posture"], ["python", "Python + Groq AI", "response engine, advisory AI"]]],
  ];
  cols.forEach(([h, c, f, items], i) => {
    const x = 0.5 + i * 3.05;
    card(s, x, 1.4, 2.85, 3.55, f);
    text(s, h, x + 0.2, 1.55, 2.5, 0.35, { fontSize: 14, bold: true, color: c });
    items.forEach(([ic, n, d], k) => {
      const y = 2.05 + k * 0.95;
      s.addShape(pres.shapes.OVAL, { x: x + 0.2, y, w: 0.62, h: 0.62, fill: { color: C.white } });
      img(s, IC(ic), x + 0.28, y + 0.08, 0.46, 0.46);
      text(s, n, x + 0.95, y + 0.02, 1.85, 0.3, { fontSize: 13.5, bold: true });
      text(s, d, x + 0.95, y + 0.32, 1.85, 0.45, { fontSize: 11, color: C.muted });
    });
  });
  speaker(s, "Yassine, 1:00", "Every tool is free and used in industry. In Jesser's part, Keycloak for identity and the three apps with their Postgres databases. In my part, OpenZiti for zero trust networking, step-ca for certificates, and Open Policy Agent for policy as code. In Youssef's part, osquery for device health and Wazuh as the SIEM, with Python code that connects Wazuh to Keycloak and Ziti, plus an AI advisor on Groq. Tailscale only links our three houses: it is cabling, not a security control.");
}

// 6. Architecture
{
  const s = pres.addSlide({ masterName: "CONTENT" });
  title(s, "Architecture");
  fitImg(s, DG("architecture"), 0.35, 0.85, 9.3, 4.4);
  speaker(s, "Yassine, 1:30", "Three PCs. On Jesser's identity PC: Keycloak and the three apps, which have no open port, with a ziti-host container and a Ziti router next to them. On my network PC: the Ziti controller, step-ca and OPA. On Youssef's PC: Wazuh with the response engine, and the employee laptop VM. Follow flow 1: the laptop's traffic goes through the encrypted Ziti overlay straight to the router next to the apps. Flow 3 is the login to Keycloak. Flow 4 is the control plane: every session is authorized by my controller. Flows 5 to 7 are monitoring and response, and flow 9 is the AI advisor, which Youssef will explain.");
}

// 7. Part 1
{
  const s = pres.addSlide({ masterName: "CONTENT" });
  title(s, "Part 1: identity with Keycloak", "BF-01 to BF-05");
  const rows = [["BF-01", "Single sign-on", "one login opens Gitea, Grafana and Wiki.js"], ["BF-02", "MFA every login", "password alone is refused; TOTP code required"], ["BF-03", "Groups to roles", "admin / dev / rh -> Admin / Editor / Viewer"], ["BF-04", "Lockout", "account locked after 5 wrong passwords"], ["BF-05", "Password policy", "weak passwords such as bob123 rejected"]];
  rows.forEach(([id, h, d], i) => {
    const y = 1.35 + i * 0.73;
    card(s, 0.5, y, 4.4, 0.62, C.blueL);
    text(s, id, 0.65, y + 0.17, 0.75, 0.3, { fontSize: 12, bold: true, color: C.blue });
    text(s, h, 1.4, y + 0.06, 3.4, 0.28, { fontSize: 14, bold: true });
    text(s, d, 1.4, y + 0.33, 3.4, 0.26, { fontSize: 11, color: C.muted });
  });
  fitImg(s, EV("part1-identity/BF-01_bob-logged-in-over-ziti.png"), 5.15, 1.35, 4.35, 3.3);
  text(s, "bob logged in over Ziti; Grafana opened without a password", 5.15, 4.72, 4.35, 0.3, { fontSize: 11, color: C.muted, italic: true, align: "center" });
  speaker(s, "Jesser, 1:30", "Keycloak is our identity provider. The three apps delegate their login to it with OpenID Connect, so one login opens all of them: that is SSO. Every login needs a code from the authenticator app; the right password alone is refused. Groups in the token become roles in the apps. After five wrong passwords the account is locked, and weak passwords are rejected. Keycloak also writes every login event to a JSON log that Wazuh reads. Keycloak stays outside Ziti on purpose: a device must be able to reach the identity provider before it proves anything, like with a cloud IdP.");
}

// 8. Part 2 network
{
  const s = pres.addSlide({ masterName: "CONTENT" });
  title(s, "Part 2: dark services with OpenZiti", "BF-06, BF-07, BF-09");
  card(s, 0.5, 1.35, 2.7, 1.55, C.tealL);
  text(s, "0", 0.5, 1.4, 2.7, 0.9, { fontSize: 54, bold: true, color: C.teal, align: "center" });
  text(s, "application ports visible to a scan from inside the network", 0.7, 2.3, 2.3, 0.55, { fontSize: 11.5, color: C.ink, align: "center" });
  card(s, 0.5, 3.05, 2.7, 1.85, C.light);
  text(s, "8 Dial policies", 0.7, 3.15, 2.4, 0.35, { fontSize: 15, bold: true, color: C.teal });
  text(s, "one per app and group, each\nAllOf(#group, #compliant)\n\nremove #compliant and every\napp disappears at once", 0.7, 3.5, 2.4, 1.35, { fontSize: 11.5, color: C.ink });
  bullets(s, [
    "Apps listen only on a private Docker network; a ziti-host container dials out to the Ziti routers. Nothing listens for them.",
    "Every device and service has an X.509 identity. Without an enrolled identity a laptop cannot even resolve gitea.ziti.",
    "A second router next to the apps keeps app traffic on one home link.",
  ], 3.45, 1.35, 6.05, 2.0, 13);
  fitImg(s, EV("part2-network/BF-06_dark-services-scan.png"), 3.45, 3.25, 6.05, 1.75);
  speaker(s, "Yassine, 1:30", "OpenZiti makes the apps dark. They have no listening port reachable from the network: a ziti-host container next to them dials out to the Ziti routers, and only enrolled devices can open a session. A scan of the server from inside the network finds SSH, Keycloak and the Ziti router, which only accepts certificates, but no app. Every device has a cryptographic identity, and eight Dial policies say which group reaches which app, and each one also requires the compliant attribute. That attribute is the switch the monitoring side uses.");
}

// 9. Part 2 mTLS + OPA
{
  const s = pres.addSlide({ masterName: "CONTENT" });
  title(s, "Part 2: mTLS to the databases and policy as code", "BF-08, BF-10");
  card(s, 0.5, 1.35, 4.35, 3.6, C.greenL);
  img(s, IC("stepca"), 0.7, 1.5, 0.5, 0.5);
  img(s, IC("postgresql"), 1.3, 1.5, 0.5, 0.5);
  text(s, "App to database: mutual TLS", 1.95, 1.58, 2.8, 0.4, { fontSize: 15, bold: true, color: C.green });
  bullets(s, ["step-ca issues server and client certificates", "Postgres accepts only TLS with a client certificate whose name matches the DB user", "plaintext and certificate-less connections refused, even from inside Docker", "90-day certificates, renewed daily by a timer"], 0.7, 2.2, 4.0, 2.6, 13);
  card(s, 5.15, 1.35, 4.35, 3.6, C.greenL);
  img(s, IC("opa"), 5.35, 1.5, 0.5, 0.5);
  text(s, "Device compliance in Rego", 6.0, 1.58, 3.3, 0.4, { fontSize: 15, bold: true, color: C.green });
  bullets(s, ["firewall on, updates healthy, no unencrypted drive, posture under 15 min old", "no data = not compliant (fail closed)", "13/13 unit tests; every decision logged to Wazuh", "API locked to the decision query"], 5.35, 2.2, 4.0, 2.6, 13);
  speaker(s, "Yassine, 1:15", "Behind the tunnel, the apps talk to their databases with mutual TLS. step-ca, our private CA, issues the certificates, and Postgres refuses any connection without one, so even an attacker inside Docker cannot connect. The compliance rule itself is code, in Rego for Open Policy Agent: firewall on, updates on, disk encrypted, recent data. If there is no data the answer is no. The policy lives in Git with thirteen unit tests, and every decision is logged. Now Youssef will show how we watch all of this and react.");
}

// 10. Part 3 monitoring
{
  const s = pres.addSlide({ masterName: "CONTENT" });
  title(s, "Part 3: posture, collection and correlation", "BF-11, BF-12");
  const st = [["4", "Wazuh agents"], ["27", "custom rules"], ["30 s", "compliance re-check"]];
  st.forEach(([n, l], i) => {
    const x = 0.5 + i * 1.5;
    card(s, x, 1.35, 1.38, 1.35, C.orangeL);
    text(s, n, x, 1.43, 1.38, 0.7, { fontSize: 30, bold: true, color: C.orange, align: "center" });
    text(s, l, x + 0.08, 2.15, 1.22, 0.5, { fontSize: 11, align: "center" });
  });
  bullets(s, [
    "osquery reports firewall, updates and disk encryption on Windows and Linux every minute",
    "Wazuh decodes Keycloak events, network probe logs, Ziti and OPA decisions",
    "Correlation turns single events into attacks: 2 wrong codes after a right password in 5 min = S1",
    "zt-sync asks OPA every 30 s and adds or removes #compliant in Ziti",
  ], 0.5, 2.95, 4.4, 2.1, 12.5);
  fitImg(s, EV("part3-monitoring/BF-12_correlated-alerts.png"), 5.1, 1.35, 4.4, 3.6);
  speaker(s, "Youssef, 1:15", "On my side, osquery checks each device's health every minute, on Windows and Linux. Four Wazuh agents send identity events from Keycloak, posture from osquery, network probes, and Ziti and OPA decisions to one place. Twenty-seven custom rules decode and correlate them. A single wrong code is noise; a right password followed by two wrong codes in five minutes is a stolen password. Every 30 seconds a sync service asks OPA if each device is compliant and sets the attribute in Ziti.");
}

// 11. Response loop
{
  const s = pres.addSlide({ masterName: "CONTENT" });
  title(s, "Part 3: automatic response", "BF-13, BF-14: the engine acts, then reports back to Wazuh");
  fitImg(s, DG("response-loop"), 0.35, 1.25, 9.3, 4.0);
  speaker(s, "Youssef, 1:15", "When a critical rule fires, Wazuh runs our response engine. In one step it ends the user's Keycloak session, which logs them out of every app, removes compliant from their device in Ziti, so there is no network path left, and pushes a notification to the admin's phone. For a stolen password it also blocks the device for fifteen minutes, because the device itself is healthy. The engine uses least-privilege credentials and logs back to Wazuh, so each revocation is an alert too. An optional AI advisor on Groq adds a short analysis, but it is never in the revocation path.");
}

// 11b. Notifications before / after AI
{
  const s = pres.addSlide({ masterName: "CONTENT" });
  title(s, "What the admin receives: before and after AI", "BF-14: live S1 attack, real phone screenshots");
  fitImg(s, EV("part3-monitoring/BF-14_phone-1-revocation.png"), 0.5, 1.3, 2.6, 3.7);
  fitImg(s, EV("part3-monitoring/BF-14_phone-2-ai-advisory.png"), 3.3, 1.3, 2.6, 3.7);
  card(s, 6.2, 1.3, 3.3, 1.65, C.redL);
  text(s, "1. Response engine", 6.4, 1.42, 3.0, 0.35, { fontSize: 15, bold: true, color: C.red });
  text(s, "what was done: Keycloak logout, Ziti access removed, 6.7 s after the alert", 6.4, 1.8, 2.95, 1.1, { fontSize: 12.5 });
  card(s, 6.2, 3.1, 3.3, 1.9, "F1EAF8");
  text(s, "2. AI advisor (Groq)", 6.4, 3.22, 3.0, 0.35, { fontSize: 15, bold: true, color: "6B3FA0" });
  text(s, "what it means: summary, likely cause and next steps, in under a second. Advisory only: the revocation had already happened.", 6.4, 3.6, 2.95, 1.35, { fontSize: 12.5 });
  speaker(s, "Youssef, 0:45", "These are the two messages my phone received during the live stolen-password attack. On the left, the response engine reports what it did: logout, Ziti access removed, 6.7 seconds after the alert. On the right, the AI advisor: Groq read the alert and explains it in plain language with a likely cause and three next steps, in under a second. The AI only advises the person on call. It never decides a revocation, so a wrong or manipulated answer cannot lock anyone out or let anyone in.");
}

// 12. Attacks
{
  const s = pres.addSlide({ masterName: "CONTENT" });
  title(s, "Five attacks, all run live", "BF-16");
  const hdr = { bold: true, color: C.white, fill: { color: C.dark2 }, fontSize: 12.5 };
  const r = (a, b, c, d) => [{ text: a, options: { bold: true, color: C.red } }, b, c, { text: d, options: { bold: true, color: C.green } }];
  s.addTable([
    [{ text: "Attack", options: hdr }, { text: "What the attacker does", options: hdr }, { text: "What the platform does", options: hdr }, { text: "Result", options: hdr }],
    r("S1 stolen password", "right password, wrong phone codes", "rule 100301: logout everywhere, device cut, 15 min hold", "revoked in 6.7 s"),
    r("S2 brute force", "many wrong passwords", "account locked; rule 100302", "detected"),
    r("S3 port scan", "nmap from inside the network", "no app port found; rule 100310", "detected, nothing to see"),
    r("S4 database probe", "connect to Postgres directly", "port closed, mTLS required; rule 100320", "detected, refused"),
    r("S5 firewall off", "malware disables the firewall", "rule 100210: logout + device cut; restored when fixed", "cut in about 30 s"),
  ], { x: 0.5, y: 1.3, w: 9.0, colW: [1.75, 2.35, 3.2, 1.7], rowH: 0.56, fontFace: BF, fontSize: 12, color: C.ink, border: { type: "solid", color: C.line, pt: 0.75 }, valign: "middle", fill: { color: C.white } });
  text(s, "Requirement: revocation in under 60 seconds.", 0.5, 4.85, 9, 0.3, { fontSize: 12, color: C.muted, italic: true });
  speaker(s, "Youssef (S1, S2, S5) + Yassine (S3, S4), 1:15", "YOUSSEF: We attacked our own platform five ways, live. Stolen password: revoked in 6.7 seconds. Brute force: the account locks and Wazuh raises an alert.\nYASSINE: The two network attacks: a port scan from inside the network finds nothing to attack, because the apps are dark, and the scan itself is detected. A direct connection to a database is refused, because Postgres requires a step-ca certificate, and it is detected too.\nYOUSSEF: And when malware turns off a laptop's firewall, the laptop loses every app in about thirty seconds, then gets access back by itself once the firewall is on again.");
}

// 13. Results
{
  const s = pres.addSlide({ masterName: "CONTENT" });
  title(s, "Results", "Measured on the running lab, 28 November 2026");
  const st = [["6.7 s", "S1: alert to full revocation", C.red], ["~30 s", "S5: firewall off to app unreachable", C.orange], ["16/16", "requirements met", C.teal], ["52/52", "automated tests pass (13 OPA + 39 Python)", C.green]];
  st.forEach(([n, l, c], i) => {
    const x = 0.5 + i * 2.28;
    card(s, x, 1.35, 2.13, 1.45, C.light);
    text(s, n, x, 1.42, 2.13, 0.75, { fontSize: 34, bold: true, color: c, align: "center" });
    text(s, l, x + 0.12, 2.18, 1.89, 0.55, { fontSize: 11, align: "center" });
  });
  fitImg(s, EV("part3-monitoring/BF-13_revocation-timeline.png"), 0.5, 3.0, 9.0, 2.15);
  speaker(s, "Jesser, 1:00", "The numbers. 6.7 seconds from the stolen-password alert to full revocation, and about 30 seconds end to end for a compromised laptop, against a 60-second target. All sixteen requirements are met and all 52 automated tests pass. The table at the bottom is every revocation of our final test day, taken from Wazuh's own alerts. Youssef will now show it live.");
}

// 14. Demo
{
  const s = pres.addSlide({ masterName: "DARK" });
  text(s, "Live demo", 0.6, 1.6, 8.8, 0.8, { fontSize: 40, bold: true, color: C.white, fontFace: HF });
  text(s, "bob logs in with MFA, then we attack: scan, database probe, brute force, compromised laptop, stolen password. Watch the clock.", 0.6, 2.45, 8.4, 0.9, { fontSize: 18, color: C.mint });
  text(s, "Fallback: recorded video (evidence/scenarios/demo-full.mp4)", 0.6, 4.6, 8.4, 0.4, { fontSize: 12, color: "7F93A3" });
  speaker(s, "Youssef, demo", "Play the demo video here, or run it live if the three PCs are on. Say what each scene shows: the attack, the alert, the revocation, the notification, and the time on the clock.");
}

// 15. Problems
{
  const s = pres.addSlide({ masterName: "CONTENT" });
  title(s, "Problems we solved", "From our problem journal (evidence/journal.md)");
  const p = [
    ["Access came back after S1", "The sync only sees device health, which was fine", "the engine writes a 15-minute hold the sync respects"],
    ["Linux firewall invisible", "osquery reads iptables; Ubuntu 24.04 uses nftables", "root probe checks the live ruleset, osquery reads its marker"],
    ["Certificates expired overnight", "24 h default; our VMs sleep at night", "90-day DB certificates and a daily renewal timer"],
    ["Grafana would not load", "traffic crossed two home links; one upload was 0.13 Mbit/s", "second Ziti router next to the apps"],
  ];
  p.forEach(([h, c, f], i) => {
    const x = 0.5 + (i % 2) * 4.6, y = 1.35 + Math.floor(i / 2) * 1.85;
    card(s, x, y, 4.4, 1.7, C.light);
    text(s, h, x + 0.2, y + 0.12, 4.0, 0.35, { fontSize: 15, bold: true, color: C.ink });
    text(s, [{ text: "Cause  ", options: { bold: true, color: C.red } }, { text: c }], x + 0.2, y + 0.55, 4.0, 0.5, { fontSize: 12 });
    text(s, [{ text: "Fix  ", options: { bold: true, color: C.green } }, { text: f }], x + 0.2, y + 1.08, 4.0, 0.5, { fontSize: 12 });
  });
  speaker(s, "Yassine, 1:00", "Building this across three houses taught us things diagrams don't show. After a stolen-password revocation, access came back thirty seconds later because the device was still healthy, so we added a revocation hold. osquery could not see the Linux firewall on Ubuntu 24.04, so we wrote a small probe. Database certificates expired while our PCs were off at night, so we moved to 90-day certificates with daily renewal. And one slow home upload broke Grafana until we placed a second Ziti router next to the apps.");
}

// 16. Limits
{
  const s = pres.addSlide({ masterName: "CONTENT" });
  title(s, "Limits and next steps for production");
  card(s, 0.5, 1.05, 4.35, 3.95, C.light);
  text(s, "Limits of our lab", 0.7, 1.2, 4.0, 0.4, { fontSize: 16, bold: true, color: C.red });
  bullets(s, ["one controller, one Keycloak, one Wazuh: no high availability", "speed depends on home internet links", "Keycloak in development mode", "lab laptop VM exempt from disk encryption", "posture checked every 60 s"], 0.7, 1.7, 4.0, 3.2, 13);
  card(s, 5.15, 1.05, 4.35, 3.95, C.tealL);
  text(s, "In production we would", 5.35, 1.2, 4.0, 0.4, { fontSize: 16, bold: true, color: C.teal });
  bullets(s, ["cluster the Ziti controller and spread routers across sites", "run Keycloak in production mode with a replicated database", "keep the CA root offline or in an HSM", "add native Ziti posture checks and an MDM feed", "HTTPS end to end inside the overlay"], 5.35, 1.7, 4.0, 3.2, 13);
  speaker(s, "Jesser, 0:45", "We are honest about the limits: no high availability, home internet links, Keycloak in development mode, and an exemption for the lab laptop's disk encryption. In production we would cluster the controller, run Keycloak in production mode, protect the CA root key, and add native posture checks.");
}

// 17. Conclusion
{
  const s = pres.addSlide({ masterName: "DARK" });
  text(s, "Being inside the network gives an attacker nothing", 0.6, 1.2, 8.8, 1.0, { fontSize: 30, bold: true, color: C.white, fontFace: HF });
  const k = [["3 checks", "identity, device, health on every access"], ["0 open app ports", "apps are dark"], ["6.7 s", "from stolen password to full revocation"]];
  k.forEach(([n, l], i) => {
    const x = 0.6 + i * 3.0;
    text(s, n, x, 2.5, 2.8, 0.6, { fontSize: 24, bold: true, color: C.mint });
    text(s, l, x, 3.1, 2.7, 0.6, { fontSize: 13, color: "C9D6E0" });
  });
  text(s, "Thank you. Questions?", 0.6, 4.35, 8.8, 0.6, { fontSize: 24, bold: true, color: C.white });
  speaker(s, "Jesser, 0:30", "To conclude: in our platform, being inside the network gives an attacker nothing. Every access is checked three ways, the apps are invisible, and attacks are answered in seconds, without changing a line of the apps. Thank you, we are happy to take your questions. (Questions: identity to Jesser, network and policy to Yassine, monitoring, response and AI to Youssef.)");
}

const out = path.join(ROOT, "report", "Zero-Trust-Access-Platform-Presentation.pptx");
pres.writeFile({ fileName: out }).then(() => console.log(out));

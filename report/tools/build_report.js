// Builds report/Zero-Trust-Access-Platform-Report.docx in the layout of a Tunisian end-of-studies report:
// formal cover with jury table, Abstract + Résumé, contents, list of figures, list of tables,
// abbreviations, General Introduction, Roman-numbered chapters (each with Introduction and Conclusion),
// General Conclusion, webography, appendices. Times New Roman 12, justified, 1.5 spacing, A4 2.5 cm margins.
// Run first: python report/tools/prep_images.py   then: node build_report.js <repo root>
const fs = require("fs");
const path = require("path");
const {
  Document, Packer, Paragraph, TextRun, HeadingLevel, AlignmentType, Table, TableRow, TableCell,
  WidthType, ShadingType, BorderStyle, ImageRun, TableOfContents, Footer, PageNumber, LevelFormat,
  SequentialIdentifier, NumberFormat, VerticalAlign, PageBorderDisplay, PageBorderOffsetFrom,
} = require("docx");

const ROOT = process.argv[2];
const img = (f) => path.join(ROOT, "report", "build", "img", f);
const icn = (f) => path.join(ROOT, "report", "diagrams", "icons", f + ".png");

const FONT = "Times New Roman";
const INK = "000000";
const CAP = "44546A";
const NAVY = "1F3864";
const CONTENT_W = 9070; // A4 21 cm - 2 x 2.5 cm

// ---------------- helpers ----------------
function runs(text, base = {}) {
  const out = [];
  const re = /(\*\*[^*]+\*\*|`[^`]+`|_[^_]+_)/g;
  let last = 0, m;
  while ((m = re.exec(text))) {
    if (m.index > last) out.push(new TextRun({ text: text.slice(last, m.index), ...base }));
    const t = m[0];
    if (t.startsWith("**")) out.push(new TextRun({ text: t.slice(2, -2), bold: true, ...base }));
    else if (t.startsWith("_")) out.push(new TextRun({ text: t.slice(1, -1), italics: true, ...base }));
    else out.push(new TextRun({ text: t.slice(1, -1), font: "Consolas", size: base.size ? base.size - 2 : 21, ...base, ...(base.font ? {} : {}) }));
    last = m.index + t.length;
  }
  if (last < text.length) out.push(new TextRun({ text: text.slice(last), ...base }));
  return out;
}
const P = (t) => new Paragraph({ children: runs(t), alignment: AlignmentType.JUSTIFIED, indent: { firstLine: 567 }, spacing: { after: 120, line: 360 } });
const PN = (t, o = {}) => new Paragraph({ children: runs(t), alignment: AlignmentType.JUSTIFIED, spacing: { after: 120, line: 360 }, ...o });
const B = (t, lvl = 0) => new Paragraph({ numbering: { reference: "bul", level: lvl }, children: runs(t), alignment: AlignmentType.JUSTIFIED, spacing: { after: 80, line: 336 } });
const A = (t) => new Paragraph({ numbering: { reference: "arrow", level: 0 }, children: runs(t), alignment: AlignmentType.JUSTIFIED, spacing: { after: 80, line: 336 } });
const N = (t) => new Paragraph({ numbering: { reference: "num", level: 0 }, children: runs(t), alignment: AlignmentType.JUSTIFIED, spacing: { after: 80, line: 336 } });

const ROMAN = ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI", "XII"];
let chap = 0, h2 = 0, h3 = 0, h4 = 0;
function CH(title) {
  chap += 1; h2 = 0;
  return new Paragraph({ heading: HeadingLevel.HEADING_1, pageBreakBefore: true, alignment: AlignmentType.CENTER,
    border: { bottom: { style: BorderStyle.SINGLE, size: 8, color: "000000", space: 10 } },
    children: [new TextRun(`Chapter ${ROMAN[chap - 1]}: ${title}`)] });
}
function UH(title) { // unnumbered chapter-level heading
  return new Paragraph({ heading: HeadingLevel.HEADING_1, pageBreakBefore: true, alignment: AlignmentType.CENTER,
    border: { bottom: { style: BorderStyle.SINGLE, size: 8, color: "000000", space: 10 } }, children: [new TextRun(title)] });
}
function H2(t) { h2 += 1; h3 = 0; return new Paragraph({ heading: HeadingLevel.HEADING_2, children: [new TextRun(`${ROMAN[h2 - 1]}. ${t}`)] }); }
function H3(t) { h3 += 1; h4 = 0; return new Paragraph({ heading: HeadingLevel.HEADING_3, children: [new TextRun(`${ROMAN[h2 - 1]}.${h3}. ${t}`)] }); }
function H4(t) { h4 += 1; return new Paragraph({ heading: HeadingLevel.HEADING_4, children: [new TextRun(`${ROMAN[h2 - 1]}.${h3}.${h4}. ${t}`)] }); }
function UH2(t) { return new Paragraph({ heading: HeadingLevel.HEADING_2, children: [new TextRun(t)] }); }

function pngSize(file) { const b = fs.readFileSync(file); return { w: b.readUInt32BE(16), h: b.readUInt32BE(20) }; }
let figNo = 0, tabNo = 0;
const nextFig = () => figNo + 1;
const nextTab = () => tabNo + 1;
function caption(label, text) {
  return new Paragraph({ style: "Caption", alignment: AlignmentType.CENTER, keepNext: label === "Table",
    spacing: label === "Table" ? { before: 200, after: 100 } : { before: 60, after: 280 },
    children: [new TextRun(`${label} `), new SequentialIdentifier(label), new TextRun(`: ${text}`)] });
}
function figure(file, text, widthIn = 6.3, maxHIn = 8.2) {
  const { w, h } = pngSize(file);
  let pw = Math.round(widthIn * 96), ph = Math.round((pw * h) / w);
  const maxH = Math.round(maxHIn * 96);
  if (ph > maxH) { ph = maxH; pw = Math.round((ph * w) / h); }
  figNo += 1;
  return [
    new Paragraph({ alignment: AlignmentType.CENTER, keepNext: true, spacing: { before: 160, after: 0, line: 240 },
      children: [new ImageRun({ type: "png", data: fs.readFileSync(file), transformation: { width: pw, height: ph },
        altText: { title: text, description: text, name: path.basename(file) } })] }),
    caption("Figure", text),
  ];
}
const bd = { style: BorderStyle.SINGLE, size: 4, color: "000000" };
const borders = { top: bd, bottom: bd, left: bd, right: bd };
const nb = { style: BorderStyle.NONE, size: 0, color: "FFFFFF" };
const noBorders = { top: nb, bottom: nb, left: nb, right: nb };
function table(headers, rows, widths, text, opts = {}) {
  const total = widths.reduce((a, b) => a + b, 0);
  const sz = opts.size || 21;
  const cell = (t, i, head) => new TableCell({
    borders, width: { size: widths[i], type: WidthType.DXA }, verticalAlign: VerticalAlign.CENTER,
    shading: head ? { fill: "D9E2F3", type: ShadingType.CLEAR, color: "auto" } : undefined,
    margins: { top: 50, bottom: 50, left: 90, right: 90 },
    children: String(t).split("\n").map((line) => new Paragraph({ spacing: { after: 20, line: 252 },
      children: runs(line, { size: sz, bold: head ? true : undefined }) })),
  });
  const out = [];
  tabNo += 1;
  out.push(caption("Table", text));
  out.push(new Table({ width: { size: total, type: WidthType.DXA }, columnWidths: widths, alignment: AlignmentType.CENTER,
    rows: [new TableRow({ tableHeader: true, children: headers.map((h, i) => cell(h, i, true)) }),
      ...rows.map((r) => new TableRow({ cantSplit: true, children: r.map((c, i) => cell(c, i, false)) }))] }));
  out.push(new Paragraph({ spacing: { after: 160 }, children: [] }));
  return out;
}
function iconTable(rows, text) { // [icon or null, name, version, role]
  const widths = [800, 1900, 1500, 4870];
  const head = ["", "Tool", "Version", "Role in the platform"];
  const cell = (c, i, headRow) => {
    let children;
    if (!headRow && i === 0 && c) {
      children = [new Paragraph({ alignment: AlignmentType.CENTER, children: [new ImageRun({ type: "png", data: fs.readFileSync(icn(c)),
        transformation: { width: 26, height: 26 }, altText: { title: c, description: c + " logo", name: c } })] })];
    } else {
      children = [new Paragraph({ spacing: { after: 20, line: 252 }, children: runs(String(c || ""), { size: 21, bold: headRow || i === 1 ? true : undefined }) })];
    }
    return new TableCell({ borders, width: { size: widths[i], type: WidthType.DXA }, verticalAlign: VerticalAlign.CENTER,
      shading: headRow ? { fill: "D9E2F3", type: ShadingType.CLEAR, color: "auto" } : undefined,
      margins: { top: 40, bottom: 40, left: 90, right: 90 }, children });
  };
  tabNo += 1;
  return [caption("Table", text), new Table({ width: { size: CONTENT_W - 0, type: WidthType.DXA }, columnWidths: widths, alignment: AlignmentType.CENTER,
    rows: [new TableRow({ tableHeader: true, children: head.map((h, i) => cell(h, i, true)) }),
      ...rows.map((r) => new TableRow({ cantSplit: true, children: r.map((c, i) => cell(c, i, false)) }))] }),
    new Paragraph({ spacing: { after: 160 }, children: [] })];
}
const centerTitle = (t, before = 0) => new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before, after: 360 },
  children: [new TextRun({ text: t, bold: true, size: 36 })] });
const ct = (t, o = {}) => new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: o.after ?? 80 },
  children: [new TextRun({ text: t, size: o.size || 28, bold: o.bold, italics: o.italics, color: o.color })] });

// ---------------- cover ----------------
const coverHeader = new Table({
  width: { size: CONTENT_W, type: WidthType.DXA }, columnWidths: [2000, 4570, 2500],
  rows: [new TableRow({ children: [
    new TableCell({ borders, width: { size: 2000, type: WidthType.DXA }, verticalAlign: VerticalAlign.CENTER,
      children: [new Paragraph({ alignment: AlignmentType.CENTER, children: [new TextRun({ text: "TEK-UP", bold: true, size: 36, color: NAVY })] }),
        new Paragraph({ alignment: AlignmentType.CENTER, children: [new TextRun({ text: "University", size: 18, color: NAVY })] })] }),
    new TableCell({ borders, width: { size: 4570, type: WidthType.DXA }, verticalAlign: VerticalAlign.CENTER, margins: { top: 60, bottom: 60, left: 80, right: 80 },
      children: ["Republic of Tunisia", "Ministry of Higher Education and Scientific Research", "TEK-UP University"].map((t, i) =>
        new Paragraph({ alignment: AlignmentType.CENTER, children: [new TextRun({ text: t, size: 18, bold: i === 2 })] })) }),
    new TableCell({ borders, width: { size: 2500, type: WidthType.DXA }, verticalAlign: VerticalAlign.CENTER, margins: { top: 60, bottom: 60, left: 80, right: 80 },
      children: [new Paragraph({ alignment: AlignmentType.CENTER, children: [new TextRun({ text: "Integrated project report", size: 18, bold: true })] }),
        new Paragraph({ alignment: AlignmentType.CENTER, children: [new TextRun({ text: "Version 1.0", size: 18 })] }),
        new Paragraph({ alignment: AlignmentType.CENTER, children: [new TextRun({ text: "November 2026", size: 18 })] })] }),
  ] })],
});
const titleBox = new Table({
  width: { size: CONTENT_W, type: WidthType.DXA }, columnWidths: [CONTENT_W],
  rows: [new TableRow({ children: [new TableCell({
    borders: { top: { style: BorderStyle.SINGLE, size: 12, color: "000000" }, bottom: { style: BorderStyle.SINGLE, size: 12, color: "000000" },
      left: { style: BorderStyle.SINGLE, size: 12, color: "000000" }, right: { style: BorderStyle.SINGLE, size: 12, color: "000000" } },
    width: { size: CONTENT_W, type: WidthType.DXA }, margins: { top: 200, bottom: 200, left: 200, right: 200 },
    children: [
      new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 120 }, children: [new TextRun({ text: "Zero Trust Access Platform", bold: true, size: 40, color: NAVY })] }),
      new Paragraph({ alignment: AlignmentType.CENTER, children: [new TextRun({ text: "Identity, device and health checks on every access, with automatic revocation in under 60 seconds, built only with open-source tools", size: 26, color: NAVY })] }),
    ] })] })],
});
const juryRow = (name, role) => new TableRow({ children: [
  new TableCell({ borders: noBorders, width: { size: 5000, type: WidthType.DXA }, children: [new Paragraph({ children: [new TextRun({ text: name, bold: true, size: 24 })] })] }),
  new TableCell({ borders: noBorders, width: { size: 4070, type: WidthType.DXA }, children: [new Paragraph({ alignment: AlignmentType.RIGHT, children: [new TextRun({ text: role, size: 24 })] })] }),
] });
const cover = [
  coverHeader,
  new Paragraph({ spacing: { before: 500, after: 160 }, alignment: AlignmentType.CENTER, children: [new TextRun({ text: "INTEGRATED PROJECT REPORT", bold: true, size: 36 })] }),
  ct("Presented in fulfilment of the integrated project requirements", { size: 26, bold: true }),
  ct("Programme: ________________________________", { size: 26 }),
  ct("Speciality: ________________________________", { size: 26, after: 300 }),
  ct("Prepared by", { size: 26, bold: true }),
  ct("Jesser", { size: 30, bold: true, after: 20 }),
  ct("Yassine", { size: 30, bold: true, after: 20 }),
  ct("Youssef Talbi", { size: 30, bold: true, after: 360 }),
  titleBox,
  new Paragraph({ spacing: { before: 360, after: 200 }, alignment: AlignmentType.CENTER, children: [new TextRun({ text: "Defended on: ____ / ____ / 20____", italics: true, size: 26 })] }),
  new Paragraph({ spacing: { after: 160 }, children: [new TextRun({ text: "Before the jury composed of:", italics: true, size: 26 })] }),
  new Table({ width: { size: CONTENT_W, type: WidthType.DXA }, columnWidths: [5000, 4070],
    rows: [juryRow("Mr./Mrs. ____________________", "President"), juryRow("Mr./Mrs. ____________________", "Examiner"), juryRow("Mr./Mrs. ____________________", "Supervisor")] }),
  new Paragraph({ spacing: { before: 700 }, alignment: AlignmentType.CENTER, children: [new TextRun({ text: "Academic year: 2026-2027", bold: true, size: 26 })] }),
];

// ---------------- front matter ----------------
const abstract = [
  centerTitle("Abstract"),
  P("Company networks still tend to trust whatever is inside them, so a stolen password or one infected laptop is often enough to reach internal applications and their databases. This project applies the Zero Trust model described in NIST SP 800-207 to remove that implicit trust. Every access to three internal applications (Gitea, Grafana and Wiki.js) is checked three ways: the user is authenticated by Keycloak with single sign-on and a one-time code, the device must hold an OpenZiti X.509 identity, and its health (firewall, updates, disk encryption) reported by osquery must satisfy a policy written in Rego and evaluated by Open Policy Agent. The applications have no open network port; they are reachable only through the OpenZiti overlay, and their databases accept only mutual TLS with certificates issued by step-ca."),
  P("Wazuh collects and correlates identity, network and posture events. When a critical rule fires, a response engine written in Python logs the user out of Keycloak, removes the device's network access in OpenZiti and notifies the administrator; a language model hosted on Groq then adds an advisory explanation. Five attack scenarios were replayed live on a lab spread over three home PCs: a stolen password led to full revocation 6.7 seconds after the alert, against a target of 60 seconds."),
  PN("**Keywords:** Zero Trust, ZTNA, OpenZiti, Keycloak, MFA, mTLS, step-ca, Open Policy Agent, osquery, Wazuh, SIEM, automated response, LLM."),
];
const resume = [
  centerTitle("Résumé", 0),
  P("Les réseaux d'entreprise accordent encore une confiance implicite à tout ce qui se trouve à l'intérieur : un mot de passe volé ou un poste infecté suffit souvent pour atteindre les applications internes et leurs bases de données. Ce projet applique le modèle Zero Trust décrit par le NIST SP 800-207 afin de supprimer cette confiance implicite. Chaque accès à trois applications internes (Gitea, Grafana et Wiki.js) est vérifié de trois façons : l'utilisateur est authentifié par Keycloak avec authentification unique et code à usage unique, l'appareil doit posséder une identité X.509 OpenZiti, et son état de sécurité (pare-feu, mises à jour, chiffrement du disque) remonté par osquery doit respecter une politique écrite en Rego et évaluée par Open Policy Agent. Les applications n'exposent aucun port réseau : elles ne sont joignables qu'à travers le réseau superposé OpenZiti, et leurs bases de données n'acceptent que du TLS mutuel avec des certificats émis par step-ca."),
  P("Wazuh collecte et corrèle les événements d'identité, de réseau et de posture. Lorsqu'une règle critique se déclenche, un moteur de réponse écrit en Python déconnecte l'utilisateur de Keycloak, retire l'accès réseau de l'appareil dans OpenZiti et prévient l'administrateur ; un modèle de langage hébergé chez Groq ajoute ensuite une explication à titre consultatif. Cinq scénarios d'attaque ont été rejoués en direct sur un laboratoire réparti sur trois PC personnels : un mot de passe volé a entraîné une révocation complète 6,7 secondes après l'alerte, pour un objectif de 60 secondes."),
  PN("**Mots-clés :** Zero Trust, ZTNA, OpenZiti, Keycloak, MFA, mTLS, step-ca, Open Policy Agent, osquery, Wazuh, SIEM, réponse automatisée, LLM."),
];
const contents = [
  new Paragraph({ pageBreakBefore: true, spacing: { after: 240 }, border: { bottom: { style: BorderStyle.SINGLE, size: 6, color: "000000", space: 6 } },
    children: [new TextRun({ text: "Contents", bold: true, size: 32 })] }),
  new TableOfContents("Contents", { hyperlink: true, headingStyleRange: "1-3" }),
  new Paragraph({ pageBreakBefore: true, spacing: { after: 240 }, border: { bottom: { style: BorderStyle.SINGLE, size: 6, color: "000000", space: 6 } },
    children: [new TextRun({ text: "List of Figures", bold: true, size: 32 })] }),
  new TableOfContents("List of Figures", { hyperlink: true, captionLabelIncludingNumbers: "Figure" }),
  new Paragraph({ pageBreakBefore: true, spacing: { after: 240 }, border: { bottom: { style: BorderStyle.SINGLE, size: 6, color: "000000", space: 6 } },
    children: [new TextRun({ text: "List of Tables", bold: true, size: 32 })] }),
  new TableOfContents("List of Tables", { hyperlink: true, captionLabelIncludingNumbers: "Table" }),
];
const abbrevRows = [
  ["ABAC", "Attribute-Based Access Control"], ["API", "Application Programming Interface"], ["CA", "Certificate Authority"],
  ["CISA", "Cybersecurity and Infrastructure Security Agency"], ["DNS", "Domain Name System"], ["HSTS", "HTTP Strict Transport Security"],
  ["IdP", "Identity Provider"], ["JWT", "JSON Web Token"], ["LLM", "Large Language Model"], ["MFA", "Multi-Factor Authentication"],
  ["mTLS", "Mutual Transport Layer Security"], ["NIST", "National Institute of Standards and Technology"], ["OIDC", "OpenID Connect"],
  ["OPA", "Open Policy Agent"], ["PA / PE / PEP", "Policy Administrator / Policy Engine / Policy Enforcement Point"], ["PKI", "Public Key Infrastructure"],
  ["SDP", "Software-Defined Perimeter"], ["SIEM", "Security Information and Event Management"], ["SOAR", "Security Orchestration, Automation and Response"],
  ["SSO", "Single Sign-On"], ["TOTP", "Time-based One-Time Password"], ["VM", "Virtual Machine"], ["VPN", "Virtual Private Network"],
  ["ZTA", "Zero Trust Architecture"], ["ZTNA", "Zero Trust Network Access"],
];
const abbrev = [
  new Paragraph({ pageBreakBefore: true, spacing: { after: 240 }, border: { bottom: { style: BorderStyle.SINGLE, size: 6, color: "000000", space: 6 } },
    children: [new TextRun({ text: "List of Abbreviations", bold: true, size: 32 })] }),
  new Table({ width: { size: CONTENT_W, type: WidthType.DXA }, columnWidths: [2200, 6870],
    rows: abbrevRows.map(([a, b]) => new TableRow({ children: [
      new TableCell({ borders: noBorders, width: { size: 2200, type: WidthType.DXA }, children: [new Paragraph({ spacing: { after: 40 }, children: [new TextRun({ text: a, bold: true })] })] }),
      new TableCell({ borders: noBorders, width: { size: 6870, type: WidthType.DXA }, children: [new Paragraph({ spacing: { after: 40 }, children: [new TextRun(b)] })] }),
    ] })) }),
];

// ---------------- General introduction ----------------
const genIntro = [
  UH("General Introduction"),
  P("For a long time, enterprise security was organised like a castle: a strong wall at the edge of the network, made of firewalls and VPN gateways, and a soft interior where users and machines trusted each other. That model assumed that whoever is inside is legitimate. Phishing, password reuse, remote work and cloud services have broken that assumption. Most serious intrusions now start with valid credentials or a compromised workstation, which places the attacker inside the wall from the first minute."),
  P("Zero Trust answers this by removing trust based on network location. Its principle, formalised by the American National Institute of Standards and Technology in Special Publication 800-207, is short: never trust, always verify. Every request to a resource is evaluated on its own, using the identity of the user, the identity and health of the device, and the context, and the evaluation continues for as long as the session lasts."),
  P("This report presents the integrated project carried out by a team of three students at TEK-UP University: the design and deployment of a Zero Trust access platform built entirely from free and open-source software, running on the members' own computers. The platform protects three internal web applications without changing their code. It verifies identity with Keycloak, hides the applications behind the OpenZiti overlay network, secures database links with certificates from step-ca, decides device compliance with Open Policy Agent, watches devices and logs with osquery and Wazuh, and revokes access automatically when an attack is detected."),
  P("The report is organised in six chapters. **Chapter I** presents the general context of the project, the analysis of the existing perimeter model, the objectives and the methodology. **Chapter II** reviews the state of the art of Zero Trust and the technologies it relies on. **Chapter III** specifies the actors, the functional and non-functional requirements and the threat model. **Chapter IV** describes the design: the architecture rules we followed, the overall architecture and the detailed design of access, policy and response. **Chapter V** covers the realisation of each part and their integration. **Chapter VI** presents the tests, the live replay of the five attack scenarios and the problems we solved. A general conclusion summarises the strengths and limits of the work and the possible future developments."),
];

// ---------------- Chapter I ----------------
const ch1 = [
  CH("General Presentation"),
  H2("Introduction"),
  P("This chapter sets the frame of the project. It presents the host institution and the team, describes the context and the weaknesses of the existing security model, and then states the motivation, the objectives, the expected deliverables and the working methodology."),
  H2("Host Institution and Team"),
  P("The project was carried out at TEK-UP University as an integrated project in the field of cybersecurity. Integrated projects at TEK-UP ask a team to bring several courses together into one working system and to defend it before a jury. The team chose a subject close to current industry practice, since many organisations are moving their remote access from VPNs to Zero Trust solutions."),
  P(`The team has three members. Each member owns one part of the platform and the requirements attached to it, and the three parts meet in a common integration phase. ${"Table " + nextTab()} summarises the split.`),
  ...table(["Part", "Owner", "Scope", "Requirements"], [
    ["Part 1: Identity", "Jesser", "Keycloak realm `zerotrust`, MFA, groups, SSO for Gitea, Grafana and Wiki.js, the application stack", "BF-01 to BF-05"],
    ["Part 2: Network and policy", "Yassine", "OpenZiti controller and routers, services and policies, step-ca and database mTLS, Open Policy Agent", "BF-06 to BF-10"],
    ["Part 3: Monitoring and response", "Youssef Talbi", "osquery posture, Wazuh collection and correlation, response engine, AI enrichment, dashboard, attack scenarios, integration", "BF-11 to BF-16"],
  ], [2000, 1400, 4070, 1600], "Team organisation and ownership of the parts"),
  H2("Project Framework"),
  H3("Project Context"),
  P("The organisation we protect is a small company with three internal web applications that stand in for any business software: Gitea for source code, Grafana for monitoring dashboards and Wiki.js for internal documentation. Each application keeps its data in a database. Employees belong to one of three departments, represented by three demo users: alice in the `admin` group, bob in `dev` (development) and carol in `rh` (human resources). Employees work from laptops that may be at home, on the move or in the office."),
  P("The lab runs on the members' personal computers, located in three different homes and linked by Tailscale, a WireGuard-based mesh. Tailscale is treated as cabling only: it lets the virtual machines reach each other across home internet connections, but it grants no access to the applications. The security boundary is OpenZiti."),
  H3("Analysis of the Existing Situation"),
  H4("Study of the Existing Model"),
  P(`Before the project, the applications were deployed the usual way: each one published a TCP port on the host (3000, 3001 and 3002), and anyone who could reach the host could reach the login page of every application. Access was protected only by each application's own login form. This corresponds to the perimeter model shown on the left of ${"Figure " + nextFig()}: the network edge is the main control, and the inside is trusted.`),
  ...figure(img("diagram-perimeter-vs-zt.png"), "From perimeter trust to Zero Trust", 6.3),
  H4("Critique of the Existing Model"),
  P("The perimeter model has weaknesses that attackers exploit every day:"),
  B("**Implicit trust in the network.** A machine inside the network, or connected through the VPN, can open a connection to every application and to the databases behind them. One stolen password or one infected laptop is enough to start exploring."),
  B("**Visible attack surface.** Every listening port can be found by a scan and attacked, including vulnerabilities in the login page itself."),
  B("**No view of device health.** A laptop with its firewall disabled or without updates is treated like a healthy one."),
  B("**One-time verification.** The user is checked at login and then trusted for hours, even if the situation changes."),
  B("**Slow, manual response.** When an alert appears, someone must notice it, understand it and disable the account by hand, which commonly takes much longer than an attacker needs."),
  H4("Proposed Solution"),
  P("We propose to replace network trust with a per-request decision based on three independent checks: who the user is, which device is used and whether that device is healthy. The applications become invisible to the network: they keep no open port and can only be reached through an authenticated, encrypted overlay. A monitoring and response layer watches identity, network and device events, correlates them, and withdraws access automatically when an attack is detected, in less than 60 seconds. The right side of the figure above summarises the target model."),
  H2("Motivation"),
  P("Three reasons motivated the choice of this subject. First, Zero Trust is now a priority for many organisations and governments, and the skills it involves (identity federation, PKI, network segmentation, detection engineering, automation) are in demand. Second, a Zero Trust platform is a good integration exercise, because it only works if identity, network and monitoring cooperate; it cannot be built by one component alone. Third, we wanted to show that the model is not reserved to large budgets: every tool we used is free, open source and used in industry."),
  H2("Aims and Objectives"),
  P("The aims of the project are grouped by part, each followed by its measurable objectives."),
  PN("**1. Identity (Part 1)**"),
  A("**Aim:** authenticate every user strongly and once for all applications."),
  A("**Objectives:** single sign-on for the three applications; a one-time code at every login; groups mapped to application roles; account lockout after five failures; a password policy that rejects weak passwords."),
  PN("**2. Network and policy (Part 2)**"),
  A("**Aim:** make the applications invisible and reachable only by enrolled, authorised and compliant devices."),
  A("**Objectives:** no published application port; an X.509 identity for every device and service; one access policy per application and group; mutual TLS between applications and databases; compliance rules written as tested code."),
  PN("**3. Monitoring and response (Part 3)**"),
  A("**Aim:** detect attacks and react automatically, faster than a human could."),
  A("**Objectives:** device posture collected from Windows and Linux; identity, access and posture events correlated in one SIEM; automatic revocation in under 60 seconds; a notification for each revocation; a dashboard of granted, denied and revoked accesses; five attack scenarios replayed and documented."),
  H2("Deliverables"),
  P("The project produces the following deliverables:"),
  B("**A working platform** deployed on three PCs, demonstrated live before the jury."),
  B("**Source code and configuration as code** in a Git repository: Keycloak exports, OpenZiti scripts, Rego policies and tests, Wazuh decoders and rules, the Python services and their unit tests, and dashboards."),
  B("**An evidence pack** that maps every requirement to a screenshot or captured terminal output."),
  B("**Documentation:** a user guide, change logs for every machine, this report, the presentation and a recorded demonstration."),
  H2("Methodology"),
  H3("Working Approach"),
  P("We worked in short iterations, inspired by agile practice. The sixteen requirements of the brief formed the backlog. Each member built and tested their part on their own virtual machine first, with a clear interface towards the others (a Ziti attribute, a log format, an API). The parts were then joined in integration steps, each closed by a check that anyone in the team could repeat. Every change made on a teammate's machine was recorded in a per-machine change log, so the owner could always understand the state of their system."),
  H3("Team Roles"),
  B("**Part owner:** each member designs, builds, tests and documents their part and is the first contact for questions about it."),
  B("**Integrator:** the owner of Part 3 also coordinated integration, because the monitoring and response layer consumes the outputs of the two other parts."),
  B("**Shared review:** design choices that affect several parts (group names, the `#compliant` attribute, the mapping between users, devices and identities) were decided together and written down."),
  H3("Phases"),
  P(`The work was organised in six phases, listed in ${"Table " + nextTab()}. Each phase had a verifiable completion criterion.`),
  ...table(["Phase", "Content", "Done when"], [
    ["1. Foundations", "Virtual machines, Tailscale mesh, Wazuh manager, Keycloak, OpenZiti controller and router", "All machines reachable; services healthy"],
    ["2. Parts standalone", "SSO and MFA; Ziti services and identities; osquery posture and the first Wazuh rule", "Each part demonstrable on its own"],
    ["3. Policy and response", "Per-group Dial policies, OPA policy and tests, compliance sync, response engine", "Removing `#compliant` cuts access; a posture alert revokes it"],
    ["4. Integration", "ziti-host next to the apps, demo laptop, `.ziti` names, ports closed, database mTLS, second router", "bob reaches the apps only through Ziti; a scan finds no app port"],
    ["5. Detection and enrichment", "Rules for the five scenarios, AI enrichment, dashboard, evidence", "Each scenario raises its alert; S1 and S5 revoke access"],
    ["6. Validation", "Live replay of the scenarios, measurements, report, presentation, video", "All requirements verified with evidence"],
  ], [2100, 4270, 2700], "Project phases"),
  H2("Conclusion"),
  P("This chapter presented the frame of the project: a small organisation whose applications are protected by a perimeter model that no longer matches today's threats, and a team of three that set out to replace it with a Zero Trust platform. The next chapter reviews the concepts and technologies on which such a platform is built."),
];

// ---------------- Chapter II ----------------
const ch2 = [
  CH("State of the Art"),
  H2("Introduction"),
  P("Zero Trust is a security model, not a product. Implementing it requires several families of technologies: identity and access management, zero trust network access, public key infrastructure, policy engines, endpoint monitoring, SIEM and automated response. This chapter introduces each of them, then compares the available solutions and justifies our choices."),
  H2("Zero Trust Architecture"),
  H3("Origin and Definition"),
  P("The term Zero Trust was popularised by John Kindervag at Forrester Research in 2010, who argued that network location should never be a source of trust. Google applied the idea internally after a major intrusion in 2009 and described its BeyondCorp architecture from 2014: employees reach internal applications from any network, and access depends only on the user and the device. In 2020, NIST published SP 800-207, which defines a Zero Trust Architecture (ZTA) as an enterprise security plan that uses Zero Trust concepts and covers component relationships, workflow planning and access policies."),
  H3("Tenets"),
  P("NIST SP 800-207 lists seven tenets. In short: all data sources and computing services are resources; all communication is secured regardless of network location; access is granted per session; access is decided by dynamic policy that includes the state of the client; the enterprise monitors the integrity and security posture of all assets; authentication and authorisation are dynamic and strictly enforced before access; and the enterprise collects as much information as possible about assets, network and communications to improve its security posture."),
  H3("Logical Components"),
  P(`The NIST model separates the decision from the enforcement. The **Policy Engine (PE)** decides whether to grant access; the **Policy Administrator (PA)** carries out that decision by opening or closing the path; together they form the Policy Decision Point. The **Policy Enforcement Point (PEP)** sits in front of the resource and enables, monitors and terminates connections. Data sources such as identity management, device state, SIEM, PKI and activity logs feed the Policy Engine. ${"Figure " + nextFig()} shows these components and, anticipating Chapter IV, the tool that plays each role in our platform.`),
  ...figure(img("diagram-nist-model.png"), "Zero Trust logical components (NIST SP 800-207) and their implementation in the project", 6.3),
  H3("Maturity Models"),
  P("The CISA Zero Trust Maturity Model (version 2.0, 2023) organises the work in five pillars: identity, devices, networks, applications and workloads, and data, with cross-cutting capabilities for visibility and analytics, automation and orchestration, and governance. Our project covers the first four pillars and the visibility and automation capabilities; data classification is outside its scope."),
  H2("Identity and Access Management"),
  H3("Single Sign-On and OpenID Connect"),
  P("Single sign-on lets a user authenticate once with an identity provider (IdP) and then access several applications without logging in again. OpenID Connect (OIDC) is the standard protocol for this on the web. It extends OAuth 2.0: the application redirects the browser to the IdP, the user authenticates there, and the IdP returns an authorisation code that the application exchanges for an ID token, a signed JSON Web Token that carries the user's identity and attributes such as group membership. The application never sees the password."),
  H3("Multi-Factor Authentication"),
  P("Multi-factor authentication combines something the user knows (a password) with something the user has (a phone) or is (a fingerprint). The time-based one-time password (TOTP, RFC 6238) is the most common free option: the IdP and an authenticator app share a secret, and both derive a 6-digit code from the secret and the current 30-second time step. A stolen password alone is then not enough to log in, and a failed second factor after a correct password is a strong signal that the password has leaked."),
  H3("Access Control Models"),
  P("Role-based access control (RBAC) grants permissions through roles, such as Admin, Editor and Viewer in Grafana. Attribute-based access control (ABAC) evaluates attributes of the user, the device and the context, which suits Zero Trust better because an attribute such as \"device compliant\" can change during a session. Our platform uses both: Keycloak groups drive application roles, and Ziti attributes drive network access."),
  H2("Zero Trust Network Access"),
  H3("From VPN to ZTNA"),
  P("A VPN connects a device to a network; once connected, the device can usually reach many hosts and ports. Zero Trust Network Access (ZTNA) connects an authenticated identity to one application at a time, according to policy, and hides everything else. The idea comes from the Software-Defined Perimeter (SDP) work of the Cloud Security Alliance: the controller authenticates first, and only then does the client learn how to reach the service."),
  H3("Dark Services and Overlay Networks"),
  P("Overlay-based ZTNA solutions such as OpenZiti go one step further: the application keeps no inbound listening port at all. A small agent next to the application makes an outbound connection to the overlay's edge routers and \"binds\" the service; clients \"dial\" the service through the overlay after the controller has checked their identity and policy. Because nothing listens, a port scan finds nothing to attack. This is called a dark service. Every participant, client or server, holds an X.509 certificate, so every hop is mutually authenticated and encrypted."),
  H2("Public Key Infrastructure and Mutual TLS"),
  P("A public key infrastructure issues and manages certificates that bind a public key to a name. In mutual TLS (mTLS), both sides of a connection present a certificate signed by a trusted certificate authority (CA), so the server knows exactly which client connects. Inside a Zero Trust platform, mTLS protects internal links such as the one between an application and its database: even an attacker who reaches the database port cannot connect without a valid client certificate. Short-lived certificates with automatic renewal limit the damage of a stolen key. step-ca, from Smallstep, is a lightweight open-source online CA designed for this use."),
  H2("Policy as Code"),
  P("Policy as code means writing access rules in a dedicated language, storing them in version control, testing them automatically and deploying them like software. Open Policy Agent (OPA), a graduated project of the Cloud Native Computing Foundation, is a general-purpose policy engine: a service sends a JSON input (for example the posture of a device) and OPA answers with a decision computed from rules written in the Rego language. Decisions can be logged, which gives an audit trail of every access decision."),
  H2("Security Monitoring and Automated Response"),
  H3("Endpoint Posture"),
  P("Device posture is the security state of an endpoint: is the firewall on, are updates applied, is the disk encrypted? osquery, created at Facebook and now a Linux Foundation project, exposes the operating system as SQL tables, so the same query can read the firewall state on Windows and Linux at a fixed interval."),
  H3("SIEM and Correlation"),
  P("A Security Information and Event Management system collects logs from many sources, normalises them, and applies rules that turn events into alerts. Correlation rules relate several events: the same user, several failures within a time window, a specific sequence. Wazuh is an open-source security platform that combines agents, log decoding, rule-based correlation, a searchable index and a dashboard. Its active response feature can run a script when a rule fires."),
  H3("Security Orchestration, Automation and Response"),
  P("SOAR tools automate the actions that follow an alert: disabling an account, isolating a host, opening a ticket, notifying the on-call analyst. In a Zero Trust architecture, this automation is what makes continuous verification real: when the context changes, the Policy Administrator must be able to withdraw access within seconds, not hours."),
  H2("Artificial Intelligence in Security Operations"),
  P("Large language models (LLMs) are increasingly used in security operations centres to summarise alerts, explain them in plain language and suggest next steps, which helps analysts triage faster. They also bring new risks. An LLM can produce a confident but wrong answer, and text controlled by an attacker, such as a username or a log line, can try to steer the model; the OWASP Top 10 for LLM Applications ranks this prompt injection risk first. The safe pattern is to keep the model advisory: it informs a human but never takes a security decision on its own, and the alert is passed to it clearly marked as data."),
  H2("Comparative Study and Technology Choices"),
  H3("Existing Solutions"),
  P("Commercial ZTNA services, such as Zscaler Private Access, Cloudflare Access or Google BeyondCorp Enterprise, offer the full model as a cloud subscription. They were excluded by the zero-budget constraint and because they hide the mechanisms we wanted to learn. Mesh VPNs such as Tailscale with access control lists are simpler but still expose ports inside the mesh. We therefore assembled the platform from open-source components."),
  H3("Choice of Tools"),
  P(`Every component had to be free, self-hosted, light enough for a home PC and used in industry. ${"Table " + nextTab()} compares the main options and states the reason for each choice.`),
  ...table(["Need", "Chosen", "Alternatives", "Reason for the choice"], [
    ["Identity provider", "Keycloak 26", "Authentik, Authelia", "Complete OIDC provider with realms, groups, TOTP, brute-force protection, password policies, event logs and an admin REST API that allows automated logout."],
    ["Zero Trust network access", "OpenZiti 2.0", "Headscale ACLs, Pomerium, Teleport", "Dark services with no listening port, an X.509 identity per device, attribute-based policies changeable through an API in seconds. An identity-aware proxy still needs an open port."],
    ["Certificate authority", "step-ca", "OpenSSL by hand, EJBCA", "Small online CA with short-lived certificates and a renewal command; EJBCA is too heavy for the lab, OpenSSL has no renewal."],
    ["Policy engine", "Open Policy Agent", "Logic inside a script", "Rules versioned in Git, unit tested and logged, independent of the service that applies them."],
    ["Device posture", "osquery", "Custom scripts, commercial MDM", "Same SQL tables on Windows and Linux; supported natively by Wazuh."],
    ["SIEM and response", "Wazuh 4.14", "ELK stack, Security Onion", "Agents, decoders, correlation, active response and dashboard in one free package."],
    ["AI enrichment", "Groq API (gpt-oss-120b)", "Local model, no AI", "Free tier, answers in under a second; a local model would not fit the lab's memory."],
    ["Notification", "ntfy", "e-mail, Telegram bot", "One HTTP POST sends a push notification to the phone, without an account."],
  ], [1700, 1500, 1700, 4170], "Comparison of the main technology choices"),
  P("The response engine, the compliance sync and the AI enrichment module are our own Python code, because no free tool connected Wazuh alerts to Keycloak and OpenZiti in the way the requirements demand."),
  H2("Conclusion"),
  P("This chapter reviewed the Zero Trust model and the technologies that implement each of its components, and justified the selection of open-source tools for our platform. The next chapter turns the brief into precise requirements and a threat model."),
];

// ---------------- Chapter III ----------------
const ch3 = [
  CH("Requirements Analysis and Specification"),
  H2("Introduction"),
  P("This chapter specifies what the platform must do. It identifies the actors, lists the functional requirements of the brief and the non-functional requirements, describes the attack scenarios that the platform must withstand, and summarises the threat model."),
  H2("Actors Identification"),
  H3("Employee"),
  P("An employee (alice, bob or carol) uses an enrolled laptop to reach the applications allowed for their department. They authenticate with a password and a one-time code, and expect single sign-on between the applications."),
  H3("Administrator"),
  P("The administrator manages users, groups, devices and policies, watches the SIEM dashboard and receives a notification on their phone for each revocation, together with an AI advisory that explains the alert."),
  H3("Attacker"),
  P("The attacker may hold a stolen password, control a machine on the internal network, or run malware on an employee laptop. The attacker tries to log in, guess passwords, scan for services, connect directly to a database, or weaken the laptop's defences."),
  H3("Automated Actors"),
  P("Three automated components act on behalf of the organisation: the **compliance sync**, which grants or removes the compliance attribute every 30 seconds; the **response engine**, which revokes access when a critical alert fires; and the **AI advisor**, which writes an explanation of serious alerts. Each one uses its own least-privilege credentials."),
  H2("Functional Requirements"),
  P(`The brief defines sixteen functional requirements, each with a proof expected at the defence (${"Table " + nextTab()}).`),
  ...table(["ID", "Requirement", "Expected proof", "Part"], [
    ["BF-01", "Single sign-on", "Log in to Gitea, then Grafana opens with no password", "1"],
    ["BF-02", "MFA on every login", "The right password without the 6-digit code is refused", "1"],
    ["BF-03", "Groups admin, dev, rh", "In Grafana alice is Admin, bob Editor, carol Viewer", "1"],
    ["BF-04", "Account lockout", "Account locked after 5 wrong passwords", "1"],
    ["BF-05", "Password policy", "`bob123` is rejected", "1"],
    ["BF-06", "Dark services", "A scan from a non-enrolled machine finds no application", "2"],
    ["BF-07", "Device identity", "A non-enrolled laptop cannot connect", "2"],
    ["BF-08", "mTLS application to database", "Certificates from step-ca; plaintext refused", "2"],
    ["BF-09", "Micro-segmentation", "Only the needed flows are allowed", "2"],
    ["BF-10", "Policy as code", "Rego in Git, tests pass, decisions logged", "2"],
    ["BF-11", "Device posture", "Firewall, disk encryption and updates checked", "3"],
    ["BF-12", "Collection and correlation", "Identity, access and posture logs correlated in Wazuh", "3"],
    ["BF-13", "Automatic revocation", "Keycloak logout and Ziti access removed in under 60 s", "3"],
    ["BF-14", "Notification", "The administrator is notified of each denial or revocation", "3"],
    ["BF-15", "Dashboard", "Accesses granted, denied and revoked", "3"],
    ["BF-16", "Attack scenarios", "Five scenarios replayed and documented", "3"],
  ], [900, 2500, 4870, 800], "Functional requirements"),
  H2("Non-Functional Requirements"),
  H3("Performance"),
  P("Access must be revoked less than 60 seconds after a critical alert. Normal use of the applications through the overlay must remain comfortable over home internet connections."),
  H3("Security"),
  P("No default password may remain in use; every automated component must use least-privilege credentials; secrets must never appear in the Git repository, in logs or in evidence; every internal link must be authenticated."),
  H3("Reliability"),
  P("The platform must fail closed: if posture data is missing or stale, or if a component cannot reach another, access is refused rather than granted. A revocation must not be undone by an automatic process while the risk persists."),
  H3("Maintainability"),
  P("Policies, detection rules, dashboards and service configuration must be stored as code, with automated tests where possible, so that the platform can be rebuilt and reviewed."),
  H3("Cost and Portability"),
  P("The budget is zero: only free and open-source software, on the members' own computers. The applications must be protected without modifying their code, which is the realistic case for third-party software."),
  H2("Attack Scenarios"),
  P(`The brief requires five attack scenarios, each with a reserved detection rule. ${"Table " + nextTab()} lists them with the corresponding MITRE ATT&CK technique.`),
  ...table(["#", "Scenario", "Attacker action", "ATT&CK", "Rule"], [
    ["S1", "Stolen password", "Knows bob's password but not bob's phone: correct password, wrong codes", "T1078 Valid Accounts", "100301"],
    ["S2", "Brute force", "Many wrong passwords against one account", "T1110 Brute Force", "100302"],
    ["S3", "Reconnaissance", "Port scan of the application server", "T1046 Network Service Discovery", "100310"],
    ["S4", "Lateral movement", "Direct connection to a database port", "TA0008 Lateral Movement", "100320"],
    ["S5", "Compromised device", "Malware turns off the laptop's firewall", "T1562.004 Disable or Modify System Firewall", "100210"],
  ], [600, 1700, 3270, 2500, 1000], "Attack scenarios and their detection rules"),
  H2("Threat Model"),
  P("The assets are the source code, dashboards and documentation held by the applications, the two databases, the user accounts in Keycloak, and the control systems themselves: the Ziti controller, the certificate authority and the SIEM. The entry points are the Keycloak login page (reachable by design), the Ziti edge routers (certificate only), SSH on the virtual machines (keys only, mesh only) and the Wazuh dashboard."),
  ...table(["Threat", "Example", "Controls"], [
    ["Credential theft", "Phished password used from the attacker's PC", "MFA at every login; S1 correlation revokes the user everywhere and holds the user's devices for 15 minutes; an attacker PC has no Ziti identity"],
    ["Password guessing", "Brute force on the login form", "Lockout after 5 failures; password policy; S2 alert"],
    ["Reconnaissance", "Port scan from a machine on the mesh", "No application port (dark services); scan detected (S3)"],
    ["Lateral movement", "Direct connection to Postgres", "Port not published; Postgres accepts only TLS with a step-ca client certificate matching the database user; S4 alert"],
    ["Compromised device", "Malware disables the firewall", "osquery posture, OPA decision, compliance attribute removed; S5 revocation with Keycloak logout"],
    ["Excessive access", "A developer reaching HR resources", "One Dial policy per application and group, each also requiring compliance"],
    ["Abuse of the automation", "Stolen engine credentials", "Ziti identity limited to reading and updating identities; Keycloak client limited to user view and management; secrets in root-only files"],
    ["Prompt injection", "Attacker text in a log reaching the LLM", "AI advisory only, never in the revocation path; alert passed as data; output parsed as JSON"],
  ], [1800, 2400, 4870], "Threat model summary"),
  H2("Constraints and Scope"),
  P("The lab is limited by the members' hardware: the demo laptop virtual machine has 2 GB of memory and the identity virtual machine about 4 GB. Links between the three homes have variable latency and, at times, very low upload bandwidth. High availability, a hardware-protected PKI, mobile devices and a commercial endpoint-management tool are out of scope."),
  H2("Conclusion"),
  P("The requirements and the threat model give a precise target: sixteen functional requirements, a 60-second revocation objective, a fail-closed behaviour and five attacks to withstand. The next chapter presents the design that meets them."),
];

// ---------------- Chapter IV ----------------
const ch4 = [
  CH("Design and Architecture"),
  H2("Introduction"),
  P("This chapter presents the design of the platform. It starts with the architecture rules that guided every decision, then describes the overall architecture and its mapping to the NIST model, and finally details the access flow, the segmentation, the compliance policy, the detection and response loop and the planning of the work."),
  H2("Architecture Rules"),
  P("Before drawing the architecture, we fixed a set of rules. They acted as a checklist during design reviews: a proposal that broke one of them had to be justified or changed."),
  ...table(["Rule", "Statement", "Consequence in the design"], [
    ["R1", "The network grants nothing", "Tailscale is cabling only; being on the mesh gives no application port, no name to resolve and no session"],
    ["R2", "No application listens on the network", "Applications keep no published port; they are reached only through OpenZiti dark services"],
    ["R3", "Three independent checks per access", "Identity (Keycloak), device (Ziti certificate) and health (osquery, OPA) must all pass; any one failing cuts access"],
    ["R4", "The identity provider stays reachable", "Keycloak remains outside the overlay, like a cloud IdP, because a device must be able to authenticate before it is trusted"],
    ["R5", "Fail closed", "Missing, stale or unreadable data means no access; a sync error never grants access"],
    ["R6", "Least privilege for automation", "The response engine and the sync use dedicated identities with only the permissions they need, authenticated by certificate or client secret"],
    ["R7", "Every action is itself an event", "The engine and the sync write JSON logs that Wazuh turns into alerts, so a revocation appears next to the attack that caused it"],
    ["R8", "Everything as code", "Policies, rules, decoders, dashboards and services live in Git with tests"],
    ["R9", "AI advises, never decides", "The LLM is outside the revocation path; its output only reaches a human"],
    ["R10", "No change to the applications", "Protection is added around the applications, so any web application can be placed behind the platform"],
  ], [700, 2700, 5670], "Architecture rules applied in the design"),
  H2("General Architecture"),
  H3("Overview"),
  P(`${"Figure " + nextFig()} shows the deployed architecture across the three PCs. The numbered flows are described in the legend of the figure and in the following sections.`),
  ...figure(img("diagram-architecture.png"), "Deployed architecture across the three PCs", 6.3),
  H3("Mapping to the NIST Model"),
  ...table(["NIST component", "In our platform"], [
    ["Subject", "An employee (alice, bob, carol) on an enrolled laptop (bob-laptop)"],
    ["Resource", "Gitea, Grafana and Wiki.js, and their databases"],
    ["Policy Engine", "OPA (device compliance) and the Wazuh rules that feed the response engine (risk events)"],
    ["Policy Administrator", "zt-sync and zt-response: they turn decisions into Ziti attribute changes and Keycloak logouts"],
    ["Policy Enforcement Points", "Keycloak for identity; the Ziti tunneler on the laptop, the edge routers and ziti-host next to the applications for network access"],
    ["Data sources", "Keycloak events, osquery posture, Wazuh, step-ca, Ziti and OPA logs"],
  ], [2600, 6470], "Platform components against the NIST logical model"),
  H3("The Three Machines"),
  H4("Identity Machine"),
  P("Keycloak runs in Docker with its own Postgres database and is published on HTTPS port 443 with a certificate for its mesh name. The three applications run in the same Docker project with no published port. A `ziti-host` container, enrolled as the identity `pc1-apps`, binds the three Ziti services and forwards them to the applications on the private Docker network. A second Ziti edge router (`router2`) runs on the same machine so that laptops connect straight to the machine that hosts the applications."),
  H4("Network and Policy Machine"),
  P("The OpenZiti controller holds identities, services and policies and is the only place where network access is decided. `router1` is a second edge router. step-ca issues the database certificates. OPA serves the compliance policy through an API that answers only the decision query and the health check."),
  H4("Monitoring Machine"),
  P("The Wazuh virtual machine runs the manager, indexer and dashboard, plus three services of ours: the response engine (called by Wazuh active response), the compliance sync (a systemd service run every 30 seconds) and the AI enrichment (a Wazuh integration). The same PC hosts the demo laptop `bob-laptop`, an Ubuntu 24.04 desktop virtual machine with the Ziti tunneler, osquery and a Wazuh agent, which plays the employee laptop in every scenario."),
  H2("Detailed Design"),
  H3("Access Decision Flow"),
  P(`${"Figure " + nextFig()} summarises the three checks applied to a single request, and the numbered steps below follow it in time.`),
  ...figure(img("diagram-access-checks.png"), "One request, three independent checks", 6.3),
  N("bob opens `http://gitea.ziti` in Firefox. The Ziti tunneler on the laptop answers the DNS query with a local address, so the name only exists on enrolled devices."),
  N("The tunneler asks the controller for a session. The controller evaluates the Dial policy `dial-gitea-dev`, which requires both `#dev` and `#compliant` on the identity."),
  N("If the policy allows it, traffic goes through the mTLS overlay to `router2` and then to `ziti-host`, which opens a connection to Gitea on the private Docker network."),
  N("Gitea redirects the browser to Keycloak. bob enters the password and the code from the phone. Keycloak returns a token with bob's groups and Gitea logs bob in. Grafana and Wiki.js then reuse the Keycloak session."),
  N("In the background, every 30 seconds, zt-sync asks OPA whether bob-laptop is compliant and adds or removes `#compliant`. When the attribute disappears, no policy matches any more and the existing circuits are closed."),
  H3("Micro-Segmentation"),
  P(`Network access is granted per application and per group. Each cell of ${"Table " + nextTab()} is one Dial policy, and each policy also requires the compliance attribute.`),
  ...table(["Application", "#admin", "#dev", "#rh", "Policy pattern"], [
    ["Gitea (source code)", "allowed", "allowed", "denied", "`dial-gitea-<group>`: AllOf(#group, #compliant)"],
    ["Grafana (dashboards)", "allowed", "allowed", "allowed", "`dial-grafana-<group>`: AllOf(#group, #compliant)"],
    ["Wiki.js (documentation)", "allowed", "allowed", "allowed", "`dial-wiki-<group>`: AllOf(#group, #compliant)"],
    ["Databases", "denied", "denied", "denied", "no Ziti service: reachable only from the applications, with mTLS"],
  ], [2200, 1000, 1000, 1000, 3870], "Access matrix (eight Dial policies)"),
  H3("Compliance Policy"),
  P("The compliance decision is written in Rego in the package `zerotrust.compliance`. A device is compliant only if all the following rules hold; otherwise the decision lists the reasons, which are logged and shown in the dashboard."),
  B("The firewall is enabled (osquery reports a healthy state)."),
  B("Automatic updates are healthy."),
  B("No drive is unencrypted, unless the device is on an explicit, documented exemption list (used for the demo laptop virtual machine)."),
  B("The posture report is less than 15 minutes old; missing data counts as non-compliant."),
  H3("Identity Mapping"),
  P("Wazuh alerts name the agent, Keycloak knows users and OpenZiti knows identities. The file `integration/mapping.yml` links them: for each Wazuh agent it gives the Keycloak user and the Ziti identity of the device. A posture alert on a device logs out its user and removes the compliance attribute of that device; an identity alert about a user, such as a stolen password, logs out the user and removes the attribute from all of that user's devices."),
  H3("Detection and Response Loop"),
  P(`${"Figure " + nextFig()} shows how events become decisions. Every signal ends in Wazuh. Rules of level 12 for S1 and S5 start the response engine; every alert of level 10 or more is also sent, in parallel, to the AI advisor.`),
  ...figure(img("diagram-response-loop.png"), "Detection and automatic response loop", 6.3),
  P("For each critical alert, the engine maps the alert to a user and devices, ends the user's Keycloak sessions through the admin API, removes `#compliant` from the device identities in OpenZiti, writes a 15-minute hold for identity-level alerts so that the sync does not restore access, sends a push notification and writes a JSON line that Wazuh turns into alert 100400."),
  H2("Product Backlog"),
  P(`${"Table " + nextTab()} presents the product backlog derived from the requirements, with its priority and owner.`),
  ...table(["Task", "Priority", "Part"], [
    ["Deploy Keycloak with HTTPS, realm, clients for the three applications", "High", "1"],
    ["Enforce TOTP, lockout and password policy; map groups to roles", "High", "1"],
    ["Deploy the Ziti controller and routers; create services and identities", "High", "2"],
    ["Write per-group Dial policies; remove published application ports", "High", "2"],
    ["Write and test the compliance policy in Rego; lock the OPA API", "High", "2"],
    ["Issue database certificates with step-ca; enforce mTLS in Postgres", "Medium", "2"],
    ["Collect posture with osquery on Windows and Linux", "High", "3"],
    ["Collect Keycloak, Ziti and OPA logs; write decoders and base rules", "High", "3"],
    ["Build the compliance sync and the response engine with tests", "High", "3"],
    ["Write correlation rules for S1 to S4", "High", "3"],
    ["Add notifications, AI enrichment and the dashboard", "Medium", "3"],
    ["Build the demo laptop and integrate all parts", "High", "All"],
    ["Replay the scenarios, collect evidence, write the report", "High", "All"],
  ], [6170, 1300, 1600], "Product backlog"),
  H2("Conclusion"),
  P("The design follows a small set of explicit rules, maps cleanly to the NIST logical model and separates decision, enforcement and monitoring. The next chapter describes how each part was built and how the parts were integrated."),
];

// ---------------- Chapter V ----------------
const ch5 = [
  CH("Realisation"),
  H2("Introduction"),
  P("This chapter moves from design to implementation. It first describes the hardware and software environment, then the realisation of each part, the AI enrichment module and the integration of the whole platform."),
  H2("Hardware and Software Environment"),
  H3("Hardware Environment"),
  P(`The platform runs on three personal computers, each hosting one or more virtual machines (${"Table " + nextTab()}).`),
  ...table(["Machine", "Owner", "System", "Role and main software"], [
    ["Identity VM", "Jesser", "Ubuntu, about 4 GB RAM, Docker", "Keycloak 26.8, Postgres 16 and 15, Gitea, Grafana OSS, Wiki.js 2, ziti-host 1.20, ziti-router 2.0.8 (router2), Wazuh agent"],
    ["Network VM", "Yassine", "Ubuntu, 23 GB disk, Docker", "OpenZiti controller and router1 2.0.8, step-ca (native), OPA 1.22.4, Wazuh agent"],
    ["Wazuh VM", "Youssef", "Ubuntu, VMware NAT", "Wazuh 4.14.9 all-in-one, response engine, compliance sync, AI enrichment"],
    ["bob-laptop VM", "Youssef", "Ubuntu 24.04 desktop, 2 GB RAM", "Firefox, ziti-edge-tunnel, osquery, Wazuh agent, Tailscale"],
    ["Windows host", "Youssef", "Windows 11", "osquery and Wazuh agent (second device for posture tests)"],
  ], [1600, 1100, 2300, 4070], "Hardware environment"),
  H3("Software Environment"),
  ...iconTable([
    ["keycloak", "Keycloak", "26.8", "Identity provider: OIDC SSO, TOTP, groups, lockout, events"],
    ["openziti", "OpenZiti", "2.0.8", "Overlay network: controller, edge routers, tunnelers, dark services"],
    ["stepca", "step-ca", "native", "Private certificate authority for database mTLS"],
    ["opa", "Open Policy Agent", "1.22.4", "Compliance decision in Rego, decision log"],
    ["osquery", "osquery", "5.24", "Device posture on Windows and Linux"],
    ["wazuh", "Wazuh", "4.14.9", "SIEM: agents, decoders, correlation, active response, dashboard"],
    ["python", "Python", "3", "Response engine, compliance sync, AI enrichment, evidence tools"],
    ["docker", "Docker Compose", "", "Packaging of the identity stack and of the Ziti components"],
    ["postgresql", "PostgreSQL", "16 / 15", "Databases of Keycloak and Wiki.js, mTLS only"],
    ["gitea", "Gitea", "latest", "Protected application: source code"],
    ["grafana", "Grafana OSS", "latest", "Protected application: dashboards"],
    ["wikijs", "Wiki.js", "2", "Protected application: documentation"],
    ["tailscale", "Tailscale", "1.104", "Lab cabling between the three homes"],
    ["ntfy", "ntfy", "service", "Push notifications to the administrator's phone"],
    [null, "Groq API", "gpt-oss-120b", "LLM used for advisory summaries of alerts"],
  ], "Software environment"),
  H2("Part 1: Identity"),
  H3("Analysis"),
  P("Part 1 covers requirements BF-01 to BF-05. The applications must delegate authentication to a single provider, every login must use a second factor, and Keycloak groups must decide the role of the user in each application."),
  H3("Realisation"),
  B("Realm `zerotrust` with OIDC clients `gitea`, `grafana` and `wikijs`. The groups `admin`, `dev` and `rh` are sent in the token and mapped to application roles; Grafana maps them to Admin, Editor and Viewer."),
  B("TOTP required for every user; brute-force detection with lockout after five failures; a password policy that rejects weak passwords such as `bob123`."),
  B("HTTPS on port 443 with a certificate for the mesh name; JSON event logs written to a file collected by the Wazuh agent `pc1-keycloak`."),
  B("A dedicated service-account client `zt-response` with only the `view-users` and `manage-users` roles, used by the response engine to log users out."),
  P(`${"Figure " + nextFig()} shows the result from the demo laptop: bob logged in to Gitea through its \`.ziti\` name, with Grafana open in a second tab without a new password prompt.`),
  ...figure(img("BF-01_bob-logged-in-over-ziti.png"), "bob logged in to Gitea over Ziti from the demo laptop (BF-01)", 5.8),
  H2("Part 2: Network and Policy"),
  H3("Analysis"),
  P("Part 2 covers BF-06 to BF-10. The applications must disappear from the network, every device must prove its identity with a certificate, access must follow the segmentation matrix, database links must use mTLS and the compliance rule must be written as tested code."),
  H3("OpenZiti Services and Policies"),
  B("Controller, two edge routers and three services `gitea`, `grafana` and `wiki`, each with an intercept configuration (`<app>.ziti:80`) and a host configuration (`<app>:3000` on the Docker network)."),
  B("One Bind policy for `#apps-host` and the eight Dial policies of the access matrix, each requiring `#compliant`."),
  B("The published application ports and the temporary HTTPS proxies were removed, so the applications are reachable only as `*.ziti` names."),
  ...figure(img("BF-09_ziti-service-policies.png"), "Ziti service policies: one Dial policy per application and group (BF-09)", 6.0),
  H3("Database Mutual TLS"),
  P("step-ca issues a server certificate for each Postgres instance and a client certificate whose common name matches the database user. Postgres accepts only `hostssl ... clientcert=verify-full` and rejects plaintext connections. Certificates last 90 days, and a systemd timer renews them daily when less than 30 days remain, so they survive the nights when the PCs are switched off."),
  ...figure(img("BF-08_db-mtls.png"), "Database connections: TLS with client certificate accepted, plaintext refused (BF-08)", 6.0),
  H3("Compliance Policy with OPA"),
  P("The Rego policy and its 13 unit tests are stored in `opa/policy/`. OPA runs as a systemd service; its API is restricted by a `system_authz` policy to the decision query and the health check, and every decision is written to a log collected by Wazuh (rule 100235)."),
  ...figure(img("BF-10_opa-tests.png"), "OPA policy tests: 13 of 13 pass (BF-10)", 6.0),
  H2("Part 3: Monitoring and Response"),
  H3("Device Posture"),
  P("osquery runs the same three queries every 60 seconds on Windows and on the Linux laptop, with identical names and columns, so one set of Wazuh rules covers both. On Ubuntu 24.04 the firewall uses nftables, which osquery's iptables table cannot see; a small root probe reads the live ruleset and writes a marker file that osquery reads."),
  ...figure(img("BF-11_posture-linux.png"), "Posture of the Linux demo laptop reported by osquery (BF-11)", 6.0),
  H3("Collection and Correlation"),
  B("Four Wazuh agents: the Windows host, the network VM, the identity VM and the demo laptop."),
  B("A decoder for the Keycloak JSON events and 27 custom rules, numbered from 100001 to 100411 (Appendix A), including the correlation rules of the five scenarios."),
  B("A log-only iptables chain on the identity VM records connection attempts to closed ports and to the database port. It feeds S3 and S4 without blocking anything."),
  ...figure(img("BF-12_correlated-alerts.png"), "Identity, access and posture alerts correlated in Wazuh (BF-12)", 6.0),
  H3("Compliance Sync and Response Engine"),
  P("The compliance sync (`zt_sync.py`, 8 unit tests) reads the latest posture of each device from Wazuh, asks OPA for a decision and adds or removes `#compliant` through the Ziti management API. It writes alerts 100230 (granted), 100231 (denied) and 100232 (error)."),
  P("The response engine (`zt_response.py`, 20 unit tests) is called by Wazuh active response on rules 100210 and 100301. It obtains one Keycloak admin token, finds the user and ends that user's sessions, removes `#compliant` from the device identities, writes the hold file, sends the notification and logs its result. Using a single token for lookup and logout brought the revocation time from 27 seconds down to 6.7 seconds over the relayed links."),
  H3("Dashboard"),
  P("The BF-15 dashboard shows accesses granted, denied and revoked from rules 100230, 100231 and 100400. It is defined as code in `wazuh/dashboards/` and imported into the Wazuh dashboard."),
  ...figure(img("BF-15_access-decisions.png"), "Access decisions: granted, denied and revoked (BF-15)", 6.0),
  H2("AI Enrichment Module"),
  P("The AI module (`ai_enrich.py`, 11 unit tests) is a Wazuh integration called for every alert of level 10 or more. It sends the alert to the Groq API, clearly wrapped as data, with instructions to answer in JSON with three fields: a short summary, the likely cause and recommended actions. The model is `openai/gpt-oss-120b` with low reasoning effort; the first model chosen, `llama-3.3-70b-versatile`, was retired by Groq during the project. The answer is posted as a separate push notification and logged as alert 100410 (100411 on error). The API key is stored in a root-only file on the Wazuh VM and never in Git."),
  P("Tested on the real S1 alert, Groq answered in 0.79 seconds. The module is advisory only: it runs after and beside the response engine and has no permission to change access, which follows rule R9."),
  H2("Integration"),
  P("Integration was the hardest part because the components live in three homes. The main steps were: enrolling `ziti-host` next to the applications, building the demo laptop from the Ubuntu cloud image, moving the applications to `.ziti` names, closing their ports, adding mTLS to the databases and finally adding `router2` next to the applications when the path through two home connections proved too slow for Grafana."),
  H2("Conclusion"),
  P("Each part was built and tested on its own and then joined to the others. The platform now enforces the three checks on every access and reacts to alerts by itself. The next chapter verifies it against the requirements and the attack scenarios."),
];

// ---------------- Chapter VI ----------------
const ch6 = [
  CH("Tests and Validation"),
  H2("Introduction"),
  P("This chapter presents how the platform was verified: automated tests of the code and policies, the live replay of the five attack scenarios with measured timings, the status of each requirement, and the main problems met during the project."),
  H2("Test Strategy"),
  P("We combined three levels of tests. Unit tests check the logic of the policy and of the Python services in isolation. Functional checks verify each requirement on the running lab, with a screenshot or a captured terminal output as evidence. Scenario tests replay each attack end to end, with the clock visible, and measure the time from the alert to the revocation."),
  H2("Automated Tests"),
  B("**OPA:** 13 Rego unit tests covering a compliant device, each failing control, stale posture, missing data and exemptions."),
  B("**Python:** 39 unit tests: 20 for the response engine (mapping, Keycloak and Ziti calls, holds, notification), 8 for the sync (decisions, holds, error handling) and 11 for the AI module (input wrapping, output parsing)."),
  H2("Attack Scenarios"),
  H3("S1: Stolen Password"),
  P("On bob-laptop, the attacker entered bob's correct password and then two wrong one-time codes within five minutes. Rule 100301 fired; the engine logged bob out of Keycloak, removed `#compliant` from bob's devices and set a 15-minute hold. Gitea stopped answering on the laptop. The revocation was complete **6.7 seconds** after the alert."),
  ...figure(img("S1_live.png"), "S1 live run: stolen password detected and bob cut off everywhere", 6.3),
  P(`For the same attack, the administrator's phone received two messages (${"Figure " + nextFig()}). The first, from the response engine, reports what was done. The second, added by the AI module a few seconds later, explains the alert in plain language with a likely cause and recommended actions. It helps the person on call decide what to check next and plays no part in the revocation, which had already happened.`),
  ...figure(img("BF-14_phone-pair.png"), "Notifications received on the administrator's phone for S1: before and with AI (BF-14)", 5.6, 4.6),
  H3("S2: Brute Force"),
  P("Six wrong passwords were entered in the login form. Keycloak locked the account and rule 100302 fired at the fifth failure within two minutes."),
  ...figure(img("S2_live-replay.png"), "S2 brute force: lockout and alert 100302", 6.3),
  H3("S3: Port Scan"),
  P("nmap scanned ports 1 to 10000 of the identity VM from the Wazuh VM, a machine on the mesh without a Ziti identity. Only SSH, Keycloak, a host service on port 80 and the certificate-only Ziti router answered; no application port was found, and `gitea.ziti` did not resolve. Rule 100310 fired for 8 or more closed ports in 60 seconds."),
  ...figure(img("BF-06_dark-services-scan.png"), "Scan from a non-enrolled machine: no application port (BF-06, S3)", 6.3),
  H3("S4: Database Probe"),
  P("A connection to port 5432 on the identity VM raised rule 100320. Even from inside the Docker network, Postgres refused the connection without a step-ca client certificate."),
  ...figure(img("S4_db-probe.png"), "S4 direct database connection attempt detected and refused", 6.3),
  H3("S5: Firewall Disabled"),
  P("`ufw disable` was run on bob-laptop. osquery reported the change at its next run, rule 100210 fired and the engine revoked access; the laptop lost every application about 30 seconds after the change, end to end. After `ufw enable`, the sync restored `#compliant` by itself 17 seconds after the next healthy report."),
  ...figure(img("S5_live-replay.png"), "S5 firewall off: revocation, then automatic restoration", 6.3),
  H3("Summary of Measurements"),
  ...table(["Measure", "Result"], [
    ["S1: alert to full revocation", "6.7 s"],
    ["S5: alert to revocation (two live runs)", "5.9 s and 14.2 s"],
    ["S5: change on the laptop to application unreachable", "about 30 s"],
    ["S5: healthy report to access restored", "17 s"],
    ["Application ports visible to a non-enrolled machine", "none"],
    ["AI advisory latency on the S1 alert", "0.79 s"],
    ["Automated tests", "13/13 OPA, 39/39 Python"],
  ], [5800, 3270], "Measured results against the 60-second objective"),
  ...figure(img("BF-13_revocation-timeline.png"), "Every revocation of the final test day, from Wazuh alerts 100400", 6.3),
  H2("Requirements Validation"),
  ...table(["ID", "Status", "Verification"], [
    ["BF-01", "Met", "Login to Gitea over Ziti, then Grafana and Wiki.js opened without a password"],
    ["BF-02", "Met", "Code requested after the correct password; wrong code refused (rule 100247)"],
    ["BF-03", "Met", "Groups admin, dev and rh sent in the token and mapped to Grafana roles"],
    ["BF-04", "Met", "Brute-force detection configured; lockout observed in S2 (rule 100243)"],
    ["BF-05", "Met", "Password policy configured; `bob123` refused"],
    ["BF-06", "Met", "Scan from the Wazuh VM: no application port; `.ziti` names do not resolve"],
    ["BF-07", "Met", "Every device and service has a Ziti identity; the Windows host without a tunneler cannot reach the applications"],
    ["BF-08", "Met", "TLS 1.3 with client certificates; plaintext and certificate-less connections refused"],
    ["BF-09", "Met", "Eight Dial policies; removing `#compliant` cut every application in S1 and S5"],
    ["BF-10", "Met", "13/13 OPA tests; decisions logged in Wazuh (rule 100235)"],
    ["BF-11", "Met", "Firewall, updates and encryption reported on Windows and Linux"],
    ["BF-12", "Met", "Four agents; identity, network, posture and access alerts in one index"],
    ["BF-13", "Met", "S1 6.7 s, S5 5.9 s and 14.2 s from alert to revocation"],
    ["BF-14", "Met", "Push notification for each revocation, plus an AI advisory"],
    ["BF-15", "Met", "Dashboard of granted, denied and revoked accesses"],
    ["BF-16", "Met", "All five scenarios replayed live with evidence and video"],
  ], [900, 900, 7270], "Requirements status"),
  H2("Problems Encountered and Solutions"),
  P("We kept a problem journal during the project. The most instructive problems are summarised below."),
  ...table(["Problem", "Cause", "Solution"], [
    ["Windows lost its route to the Ziti controller", "Ziti Desktop Edge forces the controller route through the default gateway, which breaks Tailscale", "Ziti client moved to a Linux demo laptop VM"],
    ["Ziti tunneler would not start", "Its default DNS range 100.64.0.0/10 overlaps Tailscale addresses", "Tunneler DNS range moved to 10.250.0.0/16"],
    ["Browsers refused the applications", "Keycloak sends HSTS with `includeSubDomains`, forcing HTTPS for the hostname", "Temporary HTTPS proxies, then the `.ziti` names, which are another host"],
    ["Access came back 30 s after S1", "The sync only knew device posture, which was still healthy", "The engine writes a 15-minute hold that the sync respects"],
    ["osquery could not see the Linux firewall", "Ubuntu 24.04 uses nftables; osquery reads legacy iptables", "Root probe of the live ruleset, read by osquery"],
    ["A custom decoder broke every JSON log", "Child decoder placed under Wazuh's built-in JSON decoder", "Agent-side prefix and our own root decoder"],
    ["ufw could not log the scans", "Tailscale accepts mesh traffic before ufw sees it", "Log-only chain in the mangle table"],
    ["Database certificates expired overnight", "Default lifetime of 24 hours while the PCs are off at night", "90-day certificates and a daily renewal timer"],
    ["Revocation took 27 s at first", "Two Keycloak admin tokens, each slow over the relayed path", "One token reused: 6.7 s"],
    ["Grafana failed to load over Ziti", "Traffic crossed two homes; one upload was 0.13 Mbit/s", "Second edge router next to the applications; the link was fixed (2.1 Mbit/s)"],
    ["Wazuh VM disk filled up", "The vulnerability-detection database grew to 13 GB", "Module disabled, not needed for this project"],
  ], [2500, 3285, 3285], "Main problems and their solutions"),
  H2("Conclusion"),
  P("All sixteen requirements were verified on the running lab and all five attacks were replayed live. The slowest revocation measured, about 30 seconds end to end for a compromised laptop, is half of the 60-second objective."),
];

// ---------------- General conclusion ----------------
const genConc = [
  UH("General Conclusion and Future Work"),
  P("This project set out to show that Zero Trust can be built from free tools on ordinary computers and that it changes what an attacker can do. The resulting platform checks identity, device and health for every access, hides the applications from the network and reacts to attacks by itself, within seconds."),
  UH2("Overall Strengths"),
  B("**Defence in depth with independent checks.** An attacker needs the password, the phone, an enrolled device and a healthy posture at the same time."),
  B("**Invisible applications.** Being on the internal network gives no port to attack and no name to resolve."),
  B("**Fast automatic response.** A stolen password is answered in 6.7 seconds, without human action, and every action is visible in the SIEM."),
  B("**Reproducible and auditable.** Policies, rules, dashboards and services are stored as code with 52 automated tests."),
  B("**Generic.** Any web application can be protected without changing its code, by adding a Ziti service, a Dial policy and an OIDC client."),
  UH2("Overall Weaknesses"),
  B("**Single points of failure:** one Ziti controller, one Keycloak and one Wazuh manager. If the controller's PC is off, nobody reaches the applications."),
  B("**Home networks:** paths between homes are often relayed, and performance depends on the slowest home upload."),
  B("**Lab shortcuts:** Keycloak runs in development mode; the demo laptop VM has a documented encryption exemption; the notification topic name is guessable."),
  B("**Posture granularity:** osquery runs every 60 seconds, which sets the lower bound for detecting a posture change."),
  B("**Beta feature:** the fine-grained permissions of OpenZiti used for least privilege are marked beta in version 2.0."),
  UH2("Future Work"),
  B("Run the Ziti controller as a cluster with several edge routers, and Keycloak in production mode with a highly available database."),
  B("Keep the CA root key offline or in a hardware module, and use short-lived certificates everywhere, including inside the overlay so the last hop is encrypted end to end."),
  B("Collect posture from an endpoint-management tool and add OpenZiti's native posture checks to the external sync."),
  B("Replace the hold file with a shared state store and add playbooks with an approval step for high-impact actions."),
  B("Send alerts to an on-call tool and evaluate a self-hosted language model so that no alert data leaves the organisation."),
  P("Beyond its results, the project taught us what diagrams leave out: certificates expire while machines sleep, two security tools can disagree about a network, and a home upload link can decide whether a dashboard loads. These lessons are as much a part of the work as the platform itself."),
];

// ---------------- Webography ----------------
const refs = [
  ["[1]", "S. Rose, O. Borchert, S. Mitchell, S. Connelly, \"Zero Trust Architecture\", NIST Special Publication 800-207, August 2020."],
  ["[2]", "CISA, \"Zero Trust Maturity Model\", version 2.0, April 2023."],
  ["[3]", "R. Ward, B. Beyer, \"BeyondCorp: A New Approach to Enterprise Security\", ;login:, vol. 39, no. 6, 2014."],
  ["[4]", "OpenID Foundation, \"OpenID Connect Core 1.0\", openid.net/specs/openid-connect-core-1_0.html."],
  ["[5]", "D. M'Raihi et al., \"TOTP: Time-Based One-Time Password Algorithm\", RFC 6238, IETF, 2011."],
  ["[6]", "Keycloak documentation, www.keycloak.org/documentation."],
  ["[7]", "OpenZiti documentation, openziti.io/docs."],
  ["[8]", "Smallstep, step-ca documentation, smallstep.com/docs/step-ca."],
  ["[9]", "Open Policy Agent documentation, www.openpolicyagent.org/docs."],
  ["[10]", "osquery documentation, osquery.readthedocs.io."],
  ["[11]", "Wazuh documentation, documentation.wazuh.com."],
  ["[12]", "MITRE ATT&CK, attack.mitre.org (techniques T1078, T1110, T1046, T1562.004)."],
  ["[13]", "OWASP, \"Top 10 for Large Language Model Applications\", owasp.org/www-project-top-10-for-large-language-model-applications."],
  ["[14]", "Groq documentation, console.groq.com/docs."],
  ["[15]", "ntfy documentation, docs.ntfy.sh."],
  ["[16]", "Tailscale documentation, tailscale.com/kb."],
];
const webo = [
  UH("Webography"),
  ...refs.map(([n, t]) => new Paragraph({ spacing: { after: 120, line: 300 }, indent: { left: 720, hanging: 720 }, children: [new TextRun({ text: n + "\t", bold: true }), new TextRun(t)],
    tabStops: [{ type: "left", position: 720 }] })),
];

// ---------------- Appendices ----------------
const appx = [
  UH("Appendix A: Custom Wazuh Rules"),
  ...table(["Rule", "Level", "Meaning"], [
    ["100210", "12", "Firewall disabled (S5, triggers the response engine)"],
    ["100211 / 100212", "10 / 8", "Disk not encrypted / automatic updates unhealthy"],
    ["100230 / 100231 / 100232", "5 / 8 / 7", "Compliance granted / denied / sync error"],
    ["100235", "3", "OPA decision logged"],
    ["100241 to 100247", "3 to 10", "Keycloak login, failure, lockout, logout, client error, password refused, wrong one-time code"],
    ["100301", "12", "S1 stolen password: two wrong codes after a correct password within 5 minutes (triggers the response engine)"],
    ["100302", "12", "S2 brute force: 5 failed logins in 2 minutes"],
    ["100310 / 100311", "10 / 3", "S3 port scan (8 or more closed ports in 60 s) / single closed-port attempt"],
    ["100320", "12", "S4 direct database connection attempt"],
    ["100400 / 100401 / 100402", "10 / 12 / 7", "Access revoked / revocation incomplete / unmapped agent"],
    ["100410 / 100411", "3 / 5", "AI advisory summary / AI enrichment error"],
  ], [2600, 1300, 5170], "Custom Wazuh rules"),
  UH("Appendix B: Evidence Index"),
  P("All evidence is stored in the `evidence/` folder of the repository: terminal cards rebuilt from sanitised captures, browser screenshots and the revocation timeline. `evidence/README.md` maps each file to a requirement. No secret, token, QR code or e-mail address appears in any file."),
  ...table(["Folder", "Contents"], [
    ["part1-identity", "SSO redirects, Gitea login, bob logged in over Ziti"],
    ["part2-network", "Ziti services, identities and policies; scans before and after closing the ports; database mTLS and certificates; OPA tests and decisions"],
    ["part3-monitoring", "Posture on Windows and Linux; agents; custom rules; correlated alerts; revocations and timeline; notifications; access decisions"],
    ["scenarios", "S1 to S5 cards and live replays"],
  ], [2400, 6670], "Evidence folders"),
];

// ---------------- document ----------------
const pageBorder = { style: BorderStyle.THIN_THICK_SMALL_GAP, size: 12, color: "595959", space: 24 };
const pageProps = (extra = {}) => ({
  page: {
    size: { width: 11906, height: 16838 },
    margin: { top: 1418, bottom: 1418, left: 1418, right: 1418, footer: 600 },
    borders: { pageBorders: { display: PageBorderDisplay.ALL_PAGES, offsetFrom: PageBorderOffsetFrom.PAGE },
      pageBorderTop: pageBorder, pageBorderBottom: pageBorder, pageBorderLeft: pageBorder, pageBorderRight: pageBorder },
    ...extra,
  },
});
const pageFooter = () => new Footer({ children: [new Paragraph({ alignment: AlignmentType.CENTER,
  children: [new TextRun({ children: [PageNumber.CURRENT], size: 22 })] })] });

const doc = new Document({
  creator: "Zero Trust project team",
  title: "Zero Trust Access Platform - integrated project report",
  styles: {
    default: { document: { run: { font: FONT, size: 24, color: INK }, paragraph: { spacing: { line: 360 } } } },
    paragraphStyles: [
      { id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { font: FONT, size: 44, bold: true, color: INK }, paragraph: { spacing: { before: 0, after: 480, line: 276 }, keepNext: true, outlineLevel: 0 } },
      { id: "Heading2", name: "Heading 2", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { font: FONT, size: 32, bold: true, color: INK }, paragraph: { spacing: { before: 360, after: 180, line: 276 }, keepNext: true, outlineLevel: 1 } },
      { id: "Heading3", name: "Heading 3", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { font: FONT, size: 28, bold: true, color: INK }, paragraph: { spacing: { before: 260, after: 140, line: 276 }, indent: { left: 360 }, keepNext: true, outlineLevel: 2 } },
      { id: "Heading4", name: "Heading 4", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { font: FONT, size: 24, bold: true, color: INK }, paragraph: { spacing: { before: 200, after: 100, line: 276 }, indent: { left: 720 }, keepNext: true, outlineLevel: 3 } },
      { id: "Caption", name: "Caption", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { font: "Calibri", size: 18, bold: true, italics: true, color: CAP }, paragraph: { spacing: { line: 240 } } },
    ],
  },
  numbering: { config: [
    { reference: "bul", levels: [
      { level: 0, format: LevelFormat.BULLET, text: "•", alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 720, hanging: 360 } } } },
      { level: 1, format: LevelFormat.BULLET, text: "◦", alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 1440, hanging: 360 } } } }] },
    { reference: "arrow", levels: [{ level: 0, format: LevelFormat.BULLET, text: "➢", alignment: AlignmentType.LEFT,
      style: { paragraph: { indent: { left: 1080, hanging: 360 } }, run: { font: "Segoe UI Symbol" } } }] },
    { reference: "num", levels: [{ level: 0, format: LevelFormat.DECIMAL, text: "%1.", alignment: AlignmentType.LEFT,
      style: { paragraph: { indent: { left: 720, hanging: 360 } } } }] },
  ] },
  sections: [
    { properties: { ...pageProps(), titlePage: true }, footers: { default: new Footer({ children: [new Paragraph({ children: [] })] }), first: new Footer({ children: [new Paragraph({ children: [] })] }) }, children: cover },
    { properties: pageProps({ pageNumbers: { start: 1, formatType: NumberFormat.LOWER_ROMAN } }), footers: { default: pageFooter() },
      children: [...abstract, new Paragraph({ pageBreakBefore: true, children: [] }), ...resume, ...contents, ...abbrev] },
    { properties: pageProps({ pageNumbers: { start: 1, formatType: NumberFormat.DECIMAL } }), footers: { default: pageFooter() },
      children: [...genIntro, ...ch1, ...ch2, ...ch3, ...ch4, ...ch5, ...ch6, ...genConc, ...webo, ...appx] },
  ],
});

const out = path.join(ROOT, "report", "Zero-Trust-Access-Platform-Report.docx");
Packer.toBuffer(doc).then((buf) => { fs.writeFileSync(out, buf); console.log(out, "figures:", figNo, "tables:", tabNo); });

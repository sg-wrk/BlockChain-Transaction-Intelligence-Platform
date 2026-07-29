# Phase 9: Screenshot Assets & Documentation

Directory structure and placeholders for 7 major UI sections with current state and versioning.

---

## Screenshots Manifest

| # | Section | Status | Filename | Description |
|---|---------|--------|----------|-------------|
| 1 | Dashboard Overview | 🔄 In Progress | `01-dashboard-overview.png` | Main investigation interface with transaction hash search, 4-risk breakdown, triggered rules, and recommendations |
| 2 | Narration Panel | 🔄 In Progress | `02-narration-panel.png` | AI-generated audience-aware narrative with different personas (compliance, RM, auditor, regulator) |
| 3 | Analytics & Risk | 🔄 In Progress | `03-analytics-risk.png` | Risk scoring visualization (transaction, behaviour, customer, overall) with component breakdown |
| 4 | Transaction View | 🔄 In Progress | `04-transaction-view.png` | On-chain transaction details (method, wallet, token, network, settlement ref) with decoded payload |
| 5 | Blockchain & Ledger | 🔄 In Progress | `05-blockchain-ledger.png` | Hyperledger Fabric integration, settlement verification, and reconciliation delta |
| 6 | Settings & Audience | 🔄 In Progress | `06-settings-audience.png` | Audience profile selector, role-based visibility filters, and narrative mode toggle |
| 7 | Architecture Diagrams | ✅ Complete | `07-architecture-diagrams.md` | 13 Mermaid diagrams covering all systems |

---

## Screenshot Capture Checklist

### 1. Dashboard Overview
**URL:** `http://localhost:3000`

**What to capture:**
- [ ] Transaction hash search bar at top
- [ ] 4-Risk Breakdown card (Transaction, Behaviour, Customer, Overall)
- [ ] Triggered Rules list with evidence
- [ ] Confidence badges for each risk score
- [ ] Recommendations panel with action badges
- [ ] Audience selector dropdown

**Size:** 1920×1080 (laptop view)  
**Theme:** Dark mode  
**Sample Transaction:** 0xseed002 (risky)

---

### 2. Narration Panel
**URL:** `http://localhost:3000` (scroll down)

**What to capture:**
- [ ] AI Narrative panel with 4 sections (Assessment, Key findings, Recommended actions, etc.)
- [ ] Narrative mode indicator (Gemini Flash / Template Fallback)
- [ ] Timestamp of generation
- [ ] Copy narrative button
- [ ] Export as PDF option

**Size:** 800×600 (panel only)  
**Theme:** Dark mode  
**Content:** Full narrative text visible

---

### 3. Analytics & Risk Breakdown
**URL:** `http://localhost:3000/` (Risk Breakdown section)

**What to capture:**
- [ ] 4 Risk Models: Transaction, Behaviour, Customer, Overall
- [ ] Each risk score with percentage/100
- [ ] Risk level badge (CRITICAL/HIGH/MEDIUM/LOW/NONE)
- [ ] Component contributions chart (if available)
- [ ] Historical trend (if available)

**Size:** 1400×800  
**Theme:** Dark mode  
**Highlight:** Colour-coded severity badges

---

### 4. Transaction View (Decoded On-Chain Data)
**URL:** `http://localhost:3000/transaction/0xseed002`

**What to capture:**
- [ ] Decoded transaction method (approve, transfer, withdraw, etc.)
- [ ] Method ID (function selector)
- [ ] From/to addresses (masked or truncated)
- [ ] Amount (in GBPT)
- [ ] Token name and network (Hyperledger Fabric)
- [ ] Settlement reference
- [ ] Block number and timestamp
- [ ] Raw calldata (if expanded)

**Size:** 1200×700  
**Theme:** Dark mode  
**Content:** Full decoded payload

---

### 5. Blockchain & Ledger Integration
**URL:** `http://localhost:3000/` (Blockchain section, if available)

**What to capture:**
- [ ] Hyperledger Fabric gateway status (Connected/Disconnected)
- [ ] On-chain settlement details
- [ ] Off-chain ledger total
- [ ] Reconciliation delta
- [ ] Delta severity badge (CRITICAL/HIGH/LOW/NONE)
- [ ] Transaction chain/timeline on ledger

**Size:** 1200×600  
**Theme:** Dark mode  
**Content:** Reconciliation comparison visible

---

### 6. Settings & Audience Profile
**URL:** `http://localhost:3000/audience-profile` or settings panel

**What to capture:**
- [ ] Audience dropdown selector
- [ ] 4 available options clearly visible:
  - Compliance Officer
  - Relationship Manager
  - Internal Auditor
  - FCA Examiner
- [ ] Narrative mode selector (Gemini vs Template Fallback)
- [ ] API Key input (if admin access)
- [ ] Save/Apply button
- [ ] Current selection highlighted

**Size:** 600×500  
**Theme:** Dark mode  
**Content:** All 4 audience options visible

---

### 7. Architecture Diagrams
**Format:** Mermaid diagrams rendered in dark mode

**Screenshots to capture:**
- [ ] System Architecture (HLD)
- [ ] Frontend Architecture
- [ ] Backend Services
- [ ] Database Schema (ERD)
- [ ] Request Lifecycle (sequence)
- [ ] CI/CD Pipeline
- [ ] Deployment Architecture

**Size:** Full diagram fit in 1400×900  
**Theme:** Dark mode  
**Content:** All nodes and connections visible

---

## Current Screenshot Status

```
docs-site/screenshots/
├── 01-dashboard-overview.png          [PLACEHOLDER]
├── 02-narration-panel.png             [PLACEHOLDER]
├── 03-analytics-risk.png              [PLACEHOLDER]
├── 04-transaction-view.png            [PLACEHOLDER]
├── 05-blockchain-ledger.png           [PLACEHOLDER]
├── 06-settings-audience.png           [PLACEHOLDER]
├── MANIFEST.md                        [THIS FILE]
└── README.md                          [INSTRUCTIONS]
```

---

## How to Capture Screenshots

### Automated (Puppeteer / Playwright)

**Script:** `scripts/capture-screenshots.js`

```javascript
const browser = await puppeteer.launch();
const page = await browser.newPage();

// Screenshot 1: Dashboard
await page.goto('http://localhost:3000');
await page.screenshot({
  path: 'docs-site/screenshots/01-dashboard-overview.png',
  fullPage: false,
  clip: { x: 0, y: 0, width: 1920, height: 1080 }
});

// Repeat for other sections...
await browser.close();
```

### Manual (Recommended for First Pass)

1. Open `http://localhost:3000` in browser (Dark mode enabled)
2. Search transaction 0xseed002
3. Wait for investigation to load
4. Scroll to each section and capture at 1920×1080 resolution
5. Save to `docs-site/screenshots/` with naming convention above
6. Commit to repo

---

## Screenshot Quality Standards

- **Resolution:** 1920×1080 (landscape) or section-specific (see above)
- **Theme:** Dark mode (default)
- **Contrast:** High contrast for readability
- **Content:** Current live data (0xseed001–0xseed005)
- **No PII:** Customer names encrypted, hashes are demo data only
- **Format:** PNG, optimized
- **Version:** Tag with `PHASE_9_SCREENSHOTS_v1.0`

---

## Integration with Docs Site

Screenshots are embedded in the updated `docs-site/index.html` under a new "Screenshots" section:

```html
<section class="section" id="screenshots" data-title="Screenshots">
  <h1>Platform Screenshots</h1>
  <div class="screenshot-gallery">
    <img src="screenshots/01-dashboard-overview.png" alt="Dashboard Overview" />
    <img src="screenshots/02-narration-panel.png" alt="Narration Panel" />
    <!-- etc -->
  </div>
</section>
```

---

## Version & Update Schedule

- **Current Version:** Phase 9 (3.0.0)
- **Next Review:** After each major feature release
- **Deprecation:** Screenshots older than 2 releases should be updated

---

## Related Documentation

- Main Architecture: `docs/01-ARCHITECTURE.md`
- API Reference: `docs-site/api/complete-reference.md`
- Mermaid Diagrams: `docs-site/diagrams/all-architectures.md`
- Setup Guide: `docs/05-SETUP-AND-OPERATIONS.md`

# Commercial Business Case & ROI Playbook

> **Product Positioning:** QueueSense brings real-time checkout queue visibility—normally restricted to ₹50,000+ overhead computer-vision camera deployments—down to **< ₹1,500 (~$18 USD) per counter** with **zero camera privacy risks** and **zero recurring cloud lock-in**.

---

## 1. The Hidden Cost of Invisible Queues

Retailers, canteens, and clinics lose revenue silently every peak hour:
1. **Queue Reneging (Walk-Outs):** Industry retail studies consistently show `6%–12%` of peak-hour shoppers abandon purchases when wait times appear unpredictable or exceed 8–10 minutes.
2. **Trolley-vs-Basket Illusion:** Visual headcount fails when 2 large carts take `10 minutes` while 5 single-item shoppers take `3 minutes`.
3. **Underutilized Parallel Lanes:** Without live wait signage, shoppers cluster at the nearest visible counter, creating artificial congestion while adjacent lanes sit idle.

---

## 2. Target Commercial Verticals

### A. Supermarkets & Hypermarkets
- **Deployment:** One QueueSense node mounted per checkout lane + one entrance signage screen (`/kiosk`) above the aisle entry.
- **Impact:** Balances express vs. full-trolley traffic automatically; flags managers when any lane crosses `> 10 mins` so an idle staffer can open an express lane proactively.

### B. University & Corporate Campus Canteens / QSRs
- **Deployment:** 2–4 counter units connected to local campus Wi-Fi or standalone `QueueSense-KLH-B08` SoftAP.
- **Impact:** Students and employees check live counter wait times from their phones before walking down during 15-minute breaks, eliminating crowding around food pickup counters.

### C. Clinics, Pharmacies & Diagnostic Reception
- **Deployment:** Ultrasonic billing-desk timer tracks real consultation/dispensing pace rather than static token counts.
- **Impact:** Transparent `FAST / MODERATE / BUSY` status calms waiting rooms and cuts reception desk interruptions.

---

## 3. Financial ROI Model (4-Lane Store Baseline)

Using the built-in formula in `calculate_business_roi` (`backend/queuesense_hub/engine.py`):

| Parameter | Conservative Baseline | High-Traffic Supermarket |
|---|---|---|
| Active Checkout Lanes | 4 lanes | 8 lanes |
| Hardware CapEx (@ ₹1,445 / ~$17.20 per lane) | **₹5,780 (~$69)** | **₹11,560 (~$138)** |
| Daily Customers | 600 | 1,800 |
| Average Basket Value | ₹450 | ₹650 |
| Baseline Peak Walkout Rate | 8.0% (48 walkouts/day) | 9.0% (162 walkouts/day) |
| Walkout Recovery via Live Lane Guidance | 35% (16.8 saved/day) | 35% (56.7 saved/day) |
| **Daily Recovered Revenue** | **₹7,560 / day** | **₹36,855 / day** |
| **Monthly Recovered Revenue** | **₹2,26,800 / mo** | **₹11,05,650 / mo** |
| **Hardware Payback Period** | **0.8 days** | **0.3 days** |

> **Why It Scales:** Even if QueueSense recovers **just 1 single basket per day** across the entire store, a 4-lane hardware installation pays for itself in **under 13 days**.

---

## 4. Comparison vs. Legacy Alternatives

| Capability | Manual Token Slips | Enterprise AI Camera Systems | **QueueSense** |
|---|---|---|---|
| **Hardware Cost / Lane** | ₹0–₹500 (paper ongoing) | ₹40,000–₹80,000+ | **₹965–₹1,445 one-time** |
| **Customer Privacy** | High | Low (video capture) | **100% Anonymous (IR + Sound)** |
| **Dynamic Basket-Speed Adaptation** | No | Yes (heavy compute) | **Yes (HC-SR04 + EWMA on ESP32)** |
| **Works Offline Without Internet** | Yes | Usually Cloud-Dependent | **Yes (Local SoftAP + OLED)** |
| **Multi-Lane Store Dashboard** | No | Yes (SaaS fees) | **Included (Open-Source FastAPI Hub)** |

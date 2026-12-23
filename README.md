<div align="center">

# Viroop Ramagiri

**I teach robots the boring parts of work, so people can keep the interesting ones.**

Automation & RPA engineer · Cloud · Intelligent document processing · AI agents<br>
Building at **Otto Group one.O** from Barcelona

[![LinkedIn](https://img.shields.io/badge/LinkedIn-viroopramagiri-0A66C2?style=flat-square)](https://www.linkedin.com/in/viroopramagiri/)
[![Location](https://img.shields.io/badge/based_in-Barcelona-1d6959?style=flat-square)](#)
[![UiPath](https://img.shields.io/badge/UiPath-Advanced_RPA_Developer-FA4616?style=flat-square&logo=uipath&logoColor=white)](https://credentials.uipath.com/d6825e20-59ec-409b-b2bb-721c72cd32e2)

<br>

<img src="assets/contributions-blast.svg" alt="A stick figure walks along Viroop's GitHub contribution calendar, throws a parcel into every month with contributions, and takes cover as it explodes and fills the active days" width="100%">

<sub>Every active month gets a delivery. Redrawn daily from my public contributions.</sub>

</div>

---

### `$ whoami`

```python
class Viroop:
    role       = "Automation engineer bridging enterprise operations, cloud and AI"
    based_in   = "Barcelona, Spain"
    worked_for = ["Otto Group one.O", "healthcare & banking Fortune 500 teams"]
    automates  = ["invoices", "documents", "credentials", "tickets", "cloud costs"]
    with_tools = ["UiPath", "Blue Prism", "Python", "AWS", "Azure", "GenAI"]
    languages  = {"English": "fluent", "Spanish": "getting there, ¡poco a poco!"}

    def motto(self):
        return "If you do it twice, write a bot. If the bot breaks, write a better bot."
```

### `$ tail -f bot-runs.log`

What a few of my automations look like once they're running in production:

```text
[✔] invoice-price-validation   AWS Lambda · Docker · OCRmyPDF · Python   validates supplier invoices in under 5 s
[✔] handwritten-invoice-agent  UiPath Agents · RAG · GenAI               95%+ accuracy on multilingual invoices
[✔] garment-orientation-ai     Gemini · Python                           labels front/back product photos automatically
[✔] password-rotation-bot      UiPath · Azure Key Vault                  no more broken bots over the weekend
[✔] mfa-ticket-bot             UiPath · Jira                             hands-free logins and ticket creation
[✔] aws-cost-review            GitHub Actions · CDK · Terraform          teams saving up to ~$900 a month each
```

<details>
<summary><b>Open the run details</b></summary>
<br>

**Invoice price validation:** Holiday-season price changes were slipping through supplier invoices. A serverless pipeline now picks files up from SharePoint, runs OCR inside a containerised AWS Lambda, checks every price against master data and alerts the team through Power Automate.

**Handwritten corrections agent:** A UiPath agent using RAG reads multilingual invoices, translates handwritten German notes, and gives handwritten corrections priority over the printed values, with a full audit trail.

**Garment orientation:** Gemini looks at each product photo and decides whether it shows the front or the back. The file is then renamed automatically, so nobody has to sort images by hand.

**Password rotation:** Expiring application passwords used to stop automations over weekends. A bot now rotates them and updates Azure Key Vault before anything breaks.

**AWS cost review:** A cross-team effort turned scattered cost checks into a GitHub Action that reports the top savings in under 30 seconds and switches resources off outside opening hours.

</details>

### `$ ls ~/toolbox`

![UiPath](https://img.shields.io/badge/UiPath-FA4616?style=for-the-badge&logo=uipath&logoColor=white)
![Blue Prism](https://img.shields.io/badge/Blue_Prism-0F2D52?style=for-the-badge)
![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)
![AWS](https://img.shields.io/badge/AWS-232F3E?style=for-the-badge)
![Azure](https://img.shields.io/badge/Azure-0078D4?style=for-the-badge)
![Docker](https://img.shields.io/badge/Docker-2496ED?style=for-the-badge&logo=docker&logoColor=white)
![Terraform](https://img.shields.io/badge/Terraform-844FBA?style=for-the-badge&logo=terraform&logoColor=white)
![GitHub Actions](https://img.shields.io/badge/GitHub_Actions-2088FF?style=for-the-badge&logo=githubactions&logoColor=white)
![Power Automate](https://img.shields.io/badge/Power_Automate-0066FF?style=for-the-badge)
![n8n](https://img.shields.io/badge/n8n-EA4B71?style=for-the-badge&logo=n8n&logoColor=white)
![Google Cloud](https://img.shields.io/badge/Google_Cloud-4285F4?style=for-the-badge&logo=googlecloud&logoColor=white)
![SAP](https://img.shields.io/badge/SAP-0FAAFF?style=for-the-badge&logo=sap&logoColor=white)

### `$ cat certifications.txt`

| Year | Credential |
| :--: | --- |
| 2025 | [Model Context Protocol: Hands-On with Agentic AI](https://www.linkedin.com/learning/certificates/2e2ddcfc25701fc1479a6fe29009c6185a982f925cf7618f7d9b0d308bc6e933) · [Build AI Agents and Automate Workflows with n8n](https://www.linkedin.com/learning/certificates/af8cb3b6b8e0b554e692016abc05d941deeaf4dcc3fa42736d3e8abb845b5d56) · [Git Essential Training](https://www.linkedin.com/learning/certificates/4b839beaaac5490bbd88be02dd014331ae268402af3d486d55e714b7dc620cc8) |
| 2023 | [UiPath Certified Professional Advanced RPA Developer (UiARD)](https://credentials.uipath.com/d6825e20-59ec-409b-b2bb-721c72cd32e2) · [Google Cloud Skills Badges](https://www.cloudskillsboost.google/public_profiles/b61a33f0-9c1e-4c66-9e70-038d9555ab8f) |
| 2022 | [Python Essential Training](https://www.linkedin.com/learning/certificates/517e33786bbb964a761a1920a2024046bf1418bc97a9eabb15d62e6da5360d67) · [Using Python for Automation](https://www.linkedin.com/learning/certificates/dc356009c6835f048d506e5457007118d5a821a94b04df7320ed9037a99604c2) |
| 2019 | [Blue Prism Accredited Developer (AD01)](https://www.credly.com/badges/11be5fb6-00c8-49f2-8032-22c2aaba0f95) |

### `$ grep -i "viroop" colleagues.txt`

> *"Even in challenging, high-pressure situations, Viroop kept a clear overview and reliably delivered the right solutions."*<br>
> — **Lukas Block**

> *"Highly professional, reliable and proactive. His technical skills are excellent, but what really stands out is his attitude, teamwork, and commitment."*<br>
> — **Bruno Jimenez Cubas**

### `$ ls ~/writing`

- [Getting started with UiPath Studio Web](https://www.linkedin.com/pulse/getting-started-uipath-studio-web-viroop-ramagiri-g16ze)
- [Harness the Power of UiPath PLM for Seamless Automation](https://www.linkedin.com/pulse/harness-power-uipath-plm-seamless-automation-viroop-ramagiri-0nnhf)

### `$ echo $OFF_HOURS`

Event coordinator for **The Akshaya Patra Foundation**, mentor at **St. Peter's Central Public School**, and event host for **Back Packing & City Freaks**.

---

<div align="center">

**Have a process that eats your team's week? Let's automate it.**

[Say hello on LinkedIn →](https://www.linkedin.com/in/viroopramagiri/)

</div>

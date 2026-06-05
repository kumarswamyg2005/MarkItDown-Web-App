KREA UNIVERSITY   |   Department of Biological Sciences, Sri City
IT Infrastructure Requirements Brief
REDCap Electronic Data Capture Platform — Health Research Studies
Purpose of this brief: This document gives the IT team the information needed to provision, configure,
and maintain a REDCap instance in support of active and planned health research studies. It covers what
REDCap is, who will use it, what data it holds, and the compliance requirements that govern its
deployment at Krea.
1.  What is REDCap
REDCap (Research Electronic Data Capture) is an open-source, HIPAA-compliant web application for
building and managing research databases and participant surveys. Developed at Vanderbilt University in
2004, it is used by over 6,500 institutions in 160+ countries and is free for academic and non-profit
institutions through the REDCap Consortium (projectredcap.org). It runs on a standard LAMP stack (Linux,
Apache, MySQL, PHP) installed on the institution's own servers. Because the institution hosts its own
instance, it retains complete data ownership and control — there is no data sharing with Vanderbilt or any
third party.
2.  Research Studies This Platform Will Support
| Study        | Design                | Scale              | Status                  |
| ------------ | --------------------- | ------------------ | ----------------------- |
| IRIDESCENCE  |                       |                    | IEC submission pending  |
|              | Prospective cohort —  | ~300 (Arm A,       |                         |
|              | nutritional anaemia,  | wearable) + up to  |                         |
|              | Sathyavedu Mandal,    | 1,500 (Arm B, ECG  |                         |
|              | Tirupati District     | camps)             |                         |
FEMWEAR  Longitudinal N-of-1 —  TBD (faculty and  IEC submission pending
|     | multi-platform wearable  | general population)  |     |
| --- | ------------------------ | -------------------- | --- |
monitoring, Krea cohort
| Systems Biology  |                           |              | IRB approved — active  |
| ---------------- | ------------------------- | ------------ | ---------------------- |
|                  | Cross-sectional baseline  | Faculty and  |                        |
| Baseline Health  | health, Krea community    | students     |                        |
3.  Platform Users and Access Locations
| Role         | No.  | Access location and notes                |     |
| ------------ | ---- | ---------------------------------------- | --- |
| Principal /  | 3–5  | Krea campus and remote — browser access  |     |
Co-Investigators

Field coordinators 2–3 PHC locations, Tirupati District — tablet, intermittent
connectivity (REDCap Mobile App, offline-capable)
Station data entry staff 5–8 PHC and camp locations — tablet, limited to their own data
entry fields only
External collaborators 2 Remote — upload access to specific instruments only
(Healthkon, NABL lab)
Participants (surveys and Up to Mobile phone browser — must be publicly accessible without
e-consent) 1,800 VPN
Ethics / Steering 2–4 Remote — read-only, aggregate and protocol data only
Committee
4. Sensitive Data Held on the Platform
REDCap will hold personal and sensitive personal data as defined under the DPDP Act 2023 and the IT Act
2000 Privacy Rules 2011. Data categories include:
• Health measurements: haemoglobin, blood pressure, SpO₂, BMI, anthropometrics, and several others
• Laboratory assay results: CBC, serum ferritin, B12, folate, CRP, and several others (NABL-accredited
laboratory)
• Wearable device data: heart rate, sleep, step count, SpO₂ — ingested automatically via daily API sync
from Google Fit
• Self-reported surveys: comorbidities (Cambridge Multimorbidity Index), quality of life, fatigue
• E-consent records with timestamps and version-linked consent text
• Participant identity (name, date of birth, address, phone number): stored encrypted in a separate
identity table; accessible to field coordinators only. All researcher-facing views use pseudonymous
registration numbers. Re-identification requires dual-key authorisation.
⚠ Krea University is the Data Fiduciary under the DPDP Act 2023 and the data custodian under ICMR
National Ethical Guidelines 2017. All liability for data security rests with the institution, not with
REDCap’s developers.
5. Technical Requirements
Area Requirement
Server Dedicated virtual machine (not shared hosting). Minimum: 8 GB RAM, 4 vCPU,
500 GB storage expandable to 1 TB over 5 years. Linux OS — Ubuntu 22.04 LTS
recommended.

Data residency ⚠ Physical server must be located within India: on Krea campus infrastructure, AWS
ap-south-1 (Mumbai), or Azure India Central. A signed written confirmation of
Indian data residency is required for IEC and DPDPA compliance documentation.
Software stack Apache web server, MySQL 5.7+ or MariaDB 10.3+, PHP 8.0+. REDCap is
installed manually from the Consortium download portal — not via a Linux
package manager.
Network / SSL HTTPS only (TLS 1.2+). Valid SSL certificate on a Krea subdomain (e.g.,
redcap.krea.edu.in). Port 443 open from internet — participant-facing survey
links must be accessible without VPN. Internal researcher access may be
VPN-restricted. The REDCap API endpoint must be reachable from a specified
external IP address (for automated wearable data ingestion).
Encryption at rest Full-disk or volume encryption on the server (LUKS on Linux, or cloud-native
equivalent). The MySQL database containing participant data must be encrypted
at the storage layer.
Backup Daily automated database backups retained for a minimum of 30 days. Backup
copies stored at a physically separate location within India. Annual tested
restoration drill to confirm backup integrity. Offsite backups must be encrypted
before any transmission.
Patching OS security patches applied monthly. A named IT staff member must be
designated as responsible for REDCap version updates (released several times
per year). Running an unpatched version on a server holding health data is a
material compliance risk.
Access logging Server-level access logs (Apache, SSH) retained for a minimum of 1 year per
DPDP Rules 2025, Rule 8(3). REDCap maintains its own internal audit trail;
server logs supplement this.
Email / SMS Outbound SMTP relay configured for automated survey invitations and system
alerts. SMS gateway integration (MSG91 or Exotel recommended for India)
required for participant reminders — can be configured at application or server
level.
6. Compliance Obligations Relevant to IT Configuration
Framework Obligation relevant to IT configuration

DPDP Act 2023 + Rules Data must remain in India. Reasonable security safeguards required:
2025 (Phase III: May encryption, access logging, patch management. Data breach notification to
2027) Data Protection Board within 72 hours requires a documented incident
response process and audit trail. Penalties for security failures up to ₹250
crore.
IT Act 2000 / Privacy Sensitive personal data requires ISO 27001-equivalent security practices. In
Rules 2011 (current) effect until DPDPA Phase III (May 2027); effectively concurrently applicable
now.
ICMR National Ethical Krea University is the data custodian. Server infrastructure documentation
Guidelines 2017 and data residency confirmation are required components of IEC ethics
submissions and any ICMR grant reporting.
ICMR Good Clinical Data management, confidentiality and data security (hardware, network,
Laboratory Practices application, personnel), and a disaster recovery plan are required
2021 components.
7. Institutional Prerequisite: REDCap Consortium Membership
IT cannot download or install REDCap until this step is complete. Krea must apply to join the REDCap
Consortium at projectredcap.org. Membership is free for academic institutions but requires an authorised
institutional signatory to agree to the licence terms. The application takes 3–5 business days. This step
must be initiated by research administration. Once approved, Krea receives access to download the
software, join the global support community, and receive security update notifications.
8. Questions for the IT Team Meeting
1. Data residency: Can you confirm in writing that the REDCap server will be physically located in India
(on-campus or an Indian cloud region)?
2. Dedicated VM: Can REDCap be provisioned on a dedicated virtual machine rather than a shared
hosting environment?
3. SSL / subdomain: How are SSL/TLS certificates issued and renewed for research-use subdomains of
krea.edu.in?
4. Email and SMS: Is outbound SMTP available from the server? Can we configure a connection to an
external SMS gateway (MSG91 or Exotel)?
5. Backup and restoration: What is the automated backup schedule, where are backups stored, and has a
full restoration been tested?
6. Encryption at rest: Is full-disk or volume encryption standard practice on university VMs, or does this
need to be specifically requested for this server?

7. Patch management: Who will be the named responsible staff member for monthly OS patching and
periodic REDCap version updates?
8. API access: Can the REDCap API endpoint be made accessible from a specified external cloud server
IP address (for automated wearable data sync via middleware)?
9. Offline mobile access: Is there any firewall or MDM configuration that would prevent the REDCap
Mobile App on tablets from syncing when returning to connectivity?
10. Compliance documentation: Can you provide a signed written statement confirming that
participant data is stored and processed within India? This document is required for IEC ethics
submissions and DPDPA compliance records.
Prepared by Dr. Lakshman Varanasi, Department of Biological Sciences, Krea University, Sri City, Andhra
Pradesh. · REDCap documentation: projectredcap.org/resources · DPDP Act 2023: meity.gov.in · ICMR
Guidelines 2017: icmr.gov.in
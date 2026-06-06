-- ============================================================
-- DATA GENERATION SCRIPT
-- GRC Copilot - Sample Banking Compliance Data
-- ============================================================

-- Clear existing data (in reverse dependency order)
DELETE FROM AuditLog;
DELETE FROM ConversationMessage;
DELETE FROM Conversation;
DELETE FROM EmbeddingIndex;
DELETE FROM ProcessStep;
DELETE FROM ProcessModel;
DELETE FROM RAU_Dependency;
DELETE FROM RAU_ThirdParty;
DELETE FROM MCR_Regulation;
DELETE FROM Control_MCR;
DELETE FROM Process_Service;
DELETE FROM RAU_Process;
DELETE FROM RAU_Control;
DELETE FROM Control_Risk;
DELETE FROM RAU_Risk;
DELETE FROM ThirdParty;
DELETE FROM Regulation;
DELETE FROM MCR;
DELETE FROM Service;
DELETE FROM Process;
DELETE FROM Control;
DELETE FROM Risk;
DELETE FROM RAU;


-- ============================================================
-- SERVICES
-- ============================================================

INSERT INTO Service (service_id, service_name, description) VALUES
('SVC-001', 'Payment Services', 'Domestic and international payment processing including wire transfers, ACH, and real-time payments'),
('SVC-002', 'Digital Banking', 'Online and mobile banking platforms for retail and commercial customers'),
('SVC-003', 'Trade Finance', 'Letters of credit, trade guarantees, and supply chain financing'),
('SVC-004', 'Treasury Management', 'Cash management, liquidity solutions, and corporate treasury services'),
('SVC-005', 'Wealth Management', 'Investment advisory, portfolio management, and private banking'),
('SVC-006', 'Lending Services', 'Consumer and commercial loan origination, underwriting, and servicing'),
('SVC-007', 'Capital Markets', 'Securities trading, market making, and investment banking'),
('SVC-008', 'Custody Services', 'Asset custody, settlement, and corporate actions processing');


-- ============================================================
-- PROCESSES
-- ============================================================

INSERT INTO Process (process_id, process_name, description, service_id) VALUES
('PROC-001', 'Wire Transfer Processing', 'End-to-end processing of domestic and international wire transfers including validation, screening, and settlement', 'SVC-001'),
('PROC-002', 'ACH Batch Processing', 'Automated Clearing House batch file processing for bulk payments', 'SVC-001'),
('PROC-003', 'Payment Sanctions Screening', 'Real-time screening of payment transactions against OFAC and other sanctions lists', 'SVC-001'),
('PROC-004', 'Customer Onboarding', 'New customer identity verification, KYC checks, and account setup', 'SVC-002'),
('PROC-005', 'Online Authentication', 'Multi-factor authentication and session management for digital channels', 'SVC-002'),
('PROC-006', 'Trade Document Verification', 'Verification of trade finance documents including bills of lading and invoices', 'SVC-003'),
('PROC-007', 'Cash Position Reporting', 'Daily aggregation and reporting of corporate cash positions across accounts', 'SVC-004'),
('PROC-008', 'Investment Suitability Review', 'Review of investment recommendations against client risk profiles', 'SVC-005'),
('PROC-009', 'Loan Underwriting', 'Credit assessment, collateral valuation, and loan approval workflow', 'SVC-006'),
('PROC-010', 'Securities Trade Settlement', 'Post-trade matching, clearing, and settlement of securities transactions', 'SVC-007');


-- ============================================================
-- RAUs (RISK ASSESSMENT UNITS)
-- ============================================================

INSERT INTO RAU (rau_id, rau_name, business_unit, owner, description, criticality, service_name) VALUES
('RAU-001', 'Wire Transfer Operations', 'Global Payments', 'Sarah Chen', 'Handles processing of all domestic and international wire transfers including SWIFT, Fedwire, and CHIPS. Processes approximately 15,000 wires daily with average daily value of $2.3B.', 'High', 'Payment Services'),
('RAU-002', 'ACH Payment Processing', 'Global Payments', 'Michael Torres', 'Manages ACH batch processing for payroll, vendor payments, and consumer transactions. Handles NACHA file processing and exception management.', 'High', 'Payment Services'),
('RAU-003', 'Payment Sanctions Screening', 'Financial Crime Compliance', 'Jennifer Okonkwo', 'Real-time and batch screening of all payment transactions against OFAC, EU, UN, and internal watchlists. Manages false positive resolution and escalation workflows.', 'High', 'Payment Services'),
('RAU-004', 'Digital Customer Onboarding', 'Retail Banking', 'David Park', 'Digital identity verification, KYC/AML checks, and account opening for new retail and small business customers through online and mobile channels.', 'High', 'Digital Banking'),
('RAU-005', 'Online Banking Authentication', 'Digital Channels', 'Rachel Kim', 'Manages customer authentication across digital platforms including password policies, MFA, biometric verification, and session security.', 'High', 'Digital Banking'),
('RAU-006', 'Trade Finance Operations', 'Commercial Banking', 'Robert Martinez', 'Processing of letters of credit, documentary collections, trade guarantees, and supply chain finance transactions for corporate clients.', 'Medium', 'Trade Finance'),
('RAU-007', 'Corporate Treasury Services', 'Treasury Management', 'Lisa Thompson', 'Cash management, liquidity sweeps, and corporate treasury solutions including account structures and cash concentration.', 'Medium', 'Treasury Management'),
('RAU-008', 'Investment Advisory Services', 'Wealth Management', 'James Wilson', 'Investment recommendation generation, portfolio rebalancing, and suitability reviews for high-net-worth and mass affluent clients.', 'Medium', 'Wealth Management'),
('RAU-009', 'Commercial Loan Underwriting', 'Commercial Banking', 'Angela Davis', 'Credit analysis, financial spreading, collateral assessment, and loan approval for middle-market and large corporate borrowers.', 'High', 'Lending Services'),
('RAU-010', 'Securities Settlement', 'Capital Markets', 'Thomas Lee', 'Post-trade processing including trade matching, clearing through DTCC, settlement, and fail management for equity and fixed income securities.', 'High', 'Custody Services'),
('RAU-011', 'Mortgage Loan Processing', 'Consumer Lending', 'Patricia Garcia', 'End-to-end mortgage origination including application processing, appraisal review, underwriting, and closing.', 'Medium', 'Lending Services'),
('RAU-012', 'Fraud Detection Operations', 'Enterprise Risk', 'Kevin Nguyen', 'Real-time transaction fraud monitoring, case management, and investigation for all payment channels including cards, wires, and ACH.', 'High', 'Payment Services');


-- ============================================================
-- RISKS
-- ============================================================

INSERT INTO Risk (risk_id, risk_name, description, category, inherent_rating) VALUES
('RISK-001', 'Unauthorized Payment Execution', 'Risk of unauthorized wire transfers or payments being processed due to credential compromise, insider threat, or social engineering', 'Operational', 'High'),
('RISK-002', 'Payment Data Entry Error', 'Incorrect beneficiary details, amounts, or routing information entered during payment processing leading to misdirected funds', 'Operational', 'Medium'),
('RISK-003', 'Sanctions List Screening Failure', 'Failure to identify sanctioned individuals, entities, or countries in payment transactions resulting in regulatory violations', 'Compliance', 'High'),
('RISK-004', 'KYC/CDD Non-Compliance', 'Inadequate customer due diligence leading to onboarding of high-risk customers or failure to identify beneficial owners', 'Compliance', 'High'),
('RISK-005', 'Identity Theft / Account Takeover', 'Unauthorized access to customer accounts through credential theft, SIM swapping, or session hijacking', 'Operational', 'High'),
('RISK-006', 'Trade Document Fraud', 'Submission of fraudulent bills of lading, invoices, or insurance certificates in trade finance transactions', 'Financial', 'Medium'),
('RISK-007', 'Cash Position Reporting Error', 'Inaccurate cash position data leading to incorrect liquidity decisions or overdraft situations for corporate clients', 'Operational', 'Medium'),
('RISK-008', 'Unsuitable Investment Recommendation', 'Investment products recommended to clients that do not align with their risk tolerance, investment objectives, or financial situation', 'Compliance', 'High'),
('RISK-009', 'Credit Assessment Failure', 'Inadequate credit analysis resulting in loan approvals to borrowers who subsequently default', 'Financial', 'High'),
('RISK-010', 'Securities Settlement Failure', 'Failure to deliver securities or funds on settlement date leading to buy-ins, penalties, and reputational damage', 'Operational', 'High'),
('RISK-011', 'Data Privacy Breach', 'Unauthorized disclosure of customer PII or sensitive financial information through system vulnerability or human error', 'Compliance', 'High'),
('RISK-012', 'Third-Party Service Disruption', 'Critical third-party service provider failure impacting payment processing, screening, or customer authentication', 'Operational', 'Medium'),
('RISK-013', 'Regulatory Reporting Error', 'Inaccurate or late submission of required regulatory reports to FRB, OCC, FinCEN, or other regulators', 'Compliance', 'Medium'),
('RISK-014', 'Internal Fraud', 'Employee manipulation of systems or processes for personal gain including payment diversion or unauthorized fee waivers', 'Operational', 'Medium'),
('RISK-015', 'System Outage', 'Unplanned outage of critical payment or banking systems resulting in transaction delays or customer impact', 'Operational', 'High'),
('RISK-016', 'Anti-Money Laundering Detection Failure', 'Failure to detect and report suspicious transaction patterns indicative of money laundering or terrorist financing', 'Compliance', 'High');


-- ============================================================
-- CONTROLS
-- ============================================================

INSERT INTO Control (control_id, control_name, description, control_type, is_automated, frequency) VALUES
('CTRL-001', 'Dual Authorization', 'All wire transfers exceeding $10,000 require approval from two authorized signers with segregated duties', 'Preventive', 1, 'Per Transaction'),
('CTRL-002', 'OFAC Sanctions Screening', 'Automated real-time screening of all outgoing payments against OFAC SDN list and other sanctions databases using Fircosoft', 'Detective', 1, 'Real-time'),
('CTRL-003', 'Beneficiary Account Verification', 'Automated validation of beneficiary account details against format rules and historical payment patterns', 'Detective', 1, 'Per Transaction'),
('CTRL-004', 'Payment Amount Limits', 'System-enforced transaction limits based on customer profile, channel, and payment type with breach escalation', 'Preventive', 1, 'Per Transaction'),
('CTRL-005', 'Maker-Checker Segregation', 'Separation of duties between payment initiation and payment approval with no individual able to perform both', 'Preventive', 0, 'Per Transaction'),
('CTRL-006', 'Multi-Factor Authentication', 'Requirement for two or more authentication factors for customer access to payment initiation functions', 'Preventive', 1, 'Per Session'),
('CTRL-007', 'Transaction Monitoring Rules', 'Rule-based monitoring of payment patterns to detect anomalies including velocity checks, amount spikes, and new beneficiary flags', 'Detective', 1, 'Real-time'),
('CTRL-008', 'Sanctions False Positive Review', 'Manual review workflow for sanctions screening alerts with documented disposition and escalation criteria', 'Detective', 0, 'Per Alert'),
('CTRL-009', 'KYC Verification', 'Customer identity verification using documentary and non-documentary methods with independent validation', 'Preventive', 0, 'Per Customer'),
('CTRL-010', 'Session Timeout', 'Automatic termination of inactive customer sessions after 15 minutes with re-authentication required', 'Preventive', 1, 'Continuous'),
('CTRL-011', 'Trade Document Validation', 'Cross-referencing of trade documents against independent data sources and ICC rules compliance check', 'Detective', 0, 'Per Transaction'),
('CTRL-012', 'Cash Position Reconciliation', 'Daily automated reconciliation of cash positions across all accounts with exception flagging for breaks', 'Detective', 1, 'Daily'),
('CTRL-013', 'Investment Suitability Checklist', 'Mandatory completion of client risk profile assessment before any investment recommendation is generated', 'Preventive', 0, 'Per Client'),
('CTRL-014', 'Credit Committee Review', 'All commercial loans exceeding $5M require review and approval by the credit committee with documented rationale', 'Preventive', 0, 'Per Loan'),
('CTRL-015', 'Collateral Valuation', 'Independent third-party appraisal of collateral with periodic revaluation based on asset type and risk', 'Detective', 0, 'Per Loan / Annually'),
('CTRL-016', 'Settlement Instruction Verification', 'Verification of settlement instructions against standing settlement instructions database with callback for new instructions', 'Preventive', 0, 'Per Settlement'),
('CTRL-017', 'Segregation of Duties Review', 'Quarterly review of user access rights and segregation of duties conflicts across payment and banking systems', 'Detective', 0, 'Quarterly'),
('CTRL-018', 'Change Management Approval', 'All changes to production systems require documented approval, testing evidence, and backout plan', 'Preventive', 0, 'Per Change'),
('CTRL-019', 'Data Encryption at Rest', 'AES-256 encryption of all customer PII and sensitive financial data stored in databases and file systems', 'Preventive', 1, 'Continuous'),
('CTRL-020', 'Access Control Review', 'Semi-annual review of user access rights to all critical systems with manager attestation requirement', 'Detective', 0, 'Semi-Annual'),
('CTRL-021', 'Vendor Due Diligence', 'Risk assessment and due diligence review of all critical third-party vendors before engagement and annually thereafter', 'Preventive', 0, 'Annually'),
('CTRL-022', 'Business Continuity Plan Testing', 'Annual testing of business continuity and disaster recovery plans for all critical payment and banking systems', 'Detective', 0, 'Annually'),
('CTRL-023', 'Regulatory Change Monitoring', 'Subscription to regulatory update services and quarterly review of regulatory changes against existing controls', 'Detective', 0, 'Quarterly'),
('CTRL-024', 'Fraud Case Management', 'Structured workflow for fraud case investigation, documentation, regulatory filing, and recovery actions', 'Detective', 0, 'Per Case'),
('CTRL-025', 'Reconciliation Controls', 'Automated three-way reconciliation of payment instructions, system records, and settlement confirmations', 'Detective', 1, 'Daily');


-- ============================================================
-- THIRD PARTIES
-- ============================================================

INSERT INTO ThirdParty (third_party_name, service_provided, criticality) VALUES
('SWIFT', 'Global financial messaging network for international wire transfers', 'High'),
('Fircosoft', 'Sanctions screening and watchlist filtering software', 'High'),
('FedLine', 'Federal Reserve payment and settlement services', 'High'),
('DTCC', 'Clearing and settlement for securities transactions', 'High'),
('Equifax Workforce Solutions', 'Employment and income verification for loan underwriting', 'Medium'),
('LexisNexis Risk Solutions', 'Identity verification and fraud risk scoring', 'Medium'),
('DocuSign', 'Electronic signature and document execution platform', 'Low'),
('Microsoft Azure', 'Cloud infrastructure hosting for digital banking platforms', 'High'),
('Salesforce', 'Customer relationship management for wealth management', 'Medium');


-- ============================================================
-- REGULATIONS
-- ============================================================

INSERT INTO Regulation (regulation_name, description, regulator) VALUES
('Bank Secrecy Act (BSA)', 'Requires financial institutions to assist government agencies in detecting and preventing money laundering', 'FinCEN'),
('USA PATRIOT Act', 'Enhanced customer identification and anti-money laundering requirements', 'FinCEN / OCC'),
('OFAC Sanctions', 'Economic and trade sanctions against targeted foreign countries and regimes', 'OFAC'),
('Dodd-Frank Act', 'Financial regulatory reform including enhanced prudential standards and consumer protection', 'OCC / FRB / CFPB'),
('Regulation W', 'Restrictions on transactions between banks and their affiliates', 'FRB'),
('Regulation E', 'Electronic fund transfer consumer protections and error resolution requirements', 'CFPB'),
('Regulation Z (Truth in Lending)', 'Consumer credit disclosure and protection requirements', 'CFPB'),
('SOX Section 404', 'Management assessment of internal controls over financial reporting', 'SEC'),
('Basel III', 'International regulatory framework for bank capital adequacy and liquidity', 'OCC / FRB'),
('GDPR', 'European data protection and privacy regulation', 'EU Commission'),
('CCAR (Comprehensive Capital Analysis and Review)', 'Federal Reserve stress testing and capital planning requirements', 'FRB'),
('Gramm-Leach-Bliley Act (GLBA)', 'Financial privacy and safeguards rules for customer information', 'FTC / OCC'),
('Fair Credit Reporting Act (FCRA)', 'Accuracy and privacy of consumer credit information', 'CFPB / FTC');


-- ============================================================
-- MCRs (MAJOR COMPLIANCE REQUIREMENTS)
-- ============================================================

INSERT INTO MCR (mcr_id, mcr_name, requirement, description) VALUES
('MCR-001', 'BSA/AML Transaction Monitoring', 'Implement and maintain automated transaction monitoring systems to detect suspicious activity', 'Systems must monitor all transactions for patterns indicative of money laundering including structuring, rapid movement of funds, and transactions involving high-risk jurisdictions. Suspicious activity must be escalated and filed via SAR when appropriate.'),
('MCR-002', 'Customer Identification Program', 'Verify customer identity before account opening using documentary and non-documentary methods', 'Banks must establish risk-based procedures to verify the identity of each customer to the extent reasonable and practicable. CIP must include name, date of birth, address, and identification number verification.'),
('MCR-003', 'OFAC Compliance', 'Screen all transactions and customers against OFAC sanctions lists before processing', 'Real-time screening of all transactions against current OFAC SDN and consolidated sanctions lists. Funds must be blocked and OFAC notified within 10 business days of any property being blocked.'),
('MCR-004', 'Internal Controls Over Financial Reporting', 'Design and maintain effective internal controls over financial reporting with annual assessment', 'Management must assess the effectiveness of internal controls over financial reporting and external auditors must attest to that assessment. Material weaknesses must be disclosed.'),
('MCR-005', 'Consumer Funds Transfer Protections', 'Provide disclosures, error resolution, and liability limits for consumer electronic fund transfers', 'Consumers must receive initial and periodic disclosures of terms and conditions. Error investigation must be completed within 10 business days. Consumer liability for unauthorized transfers is limited.'),
('MCR-006', 'Affiliate Transaction Restrictions', 'Ensure all transactions with bank affiliates are on market terms within quantitative limits', 'Covered transactions between a bank and its affiliates are limited to 10% of capital for any single affiliate and 20% for all affiliates. All transactions must be on arms-length terms.'),
('MCR-007', 'Information Security Program', 'Implement comprehensive written information security program to protect customer information', 'Banks must develop and maintain a comprehensive information security program appropriate to size and complexity. Must include risk assessment, access controls, encryption, and vendor management.'),
('MCR-008', 'Stress Testing Requirements', 'Conduct annual stress tests demonstrating capital adequacy under adverse scenarios', 'Banks with assets over $100 billion must conduct annual company-run stress tests under baseline, adverse, and severely adverse scenarios. Results must be reported to the Federal Reserve.'),
('MCR-009', 'Investment Adviser Fiduciary Duty', 'Ensure investment recommendations are in the best interest of the client', 'Investment recommendations must be suitable for the client based on risk tolerance, investment objectives, financial situation, and other relevant factors. Conflicts of interest must be disclosed.'),
('MCR-010', 'Capital Adequacy Requirements', 'Maintain minimum capital ratios including CET1, Tier 1, and Total Capital', 'Banks must maintain Common Equity Tier 1 ratio of at least 4.5%, Tier 1 capital ratio of at least 6%, and Total capital ratio of at least 8%. Capital conservation buffer of 2.5% additionally required.'),
('MCR-011', 'Data Privacy Requirements', 'Protect personal data and provide individuals rights over their data', 'Personal data must be processed lawfully, fairly, and transparently. Individuals have rights to access, rectify, and erase their data. Data breaches must be reported within 72 hours.'),
('MCR-012', 'Credit Report Accuracy', 'Ensure the accuracy and privacy of consumer credit information', 'Furnishers must establish reasonable procedures to ensure accuracy of information provided to credit reporting agencies. Must investigate consumer disputes within 30 days and correct inaccurate information.'),
('MCR-013', 'Suspicious Activity Reporting', 'File SARs for known or suspected violations of law or suspicious transactions', 'SAR must be filed within 30 calendar days of detecting known or suspected criminal violation or suspicious activity. Supporting documentation must be maintained for 5 years from filing date.'),
('MCR-014', 'Vendor Risk Management', 'Assess and monitor risks associated with third-party service provider relationships', 'Banks must conduct due diligence on third-party vendors before engagement, including financial condition, reputation, and controls assessment. Ongoing monitoring must be risk-based and documented.');


-- ============================================================
-- RAU → RISK MAPPINGS
-- ============================================================

INSERT INTO RAU_Risk (rau_id, risk_id) VALUES
('RAU-001', 'RISK-001'), ('RAU-001', 'RISK-002'), ('RAU-001', 'RISK-003'), ('RAU-001', 'RISK-012'), ('RAU-001', 'RISK-014'), ('RAU-001', 'RISK-015'),
('RAU-002', 'RISK-001'), ('RAU-002', 'RISK-002'), ('RAU-002', 'RISK-015'), ('RAU-002', 'RISK-014'),
('RAU-003', 'RISK-003'), ('RAU-003', 'RISK-013'), ('RAU-003', 'RISK-016'), ('RAU-003', 'RISK-012'),
('RAU-004', 'RISK-004'), ('RAU-004', 'RISK-011'), ('RAU-004', 'RISK-005'),
('RAU-005', 'RISK-005'), ('RAU-005', 'RISK-011'), ('RAU-005', 'RISK-015'),
('RAU-006', 'RISK-006'), ('RAU-006', 'RISK-002'), ('RAU-006', 'RISK-014'),
('RAU-007', 'RISK-007'), ('RAU-007', 'RISK-012'), ('RAU-007', 'RISK-015'),
('RAU-008', 'RISK-008'), ('RAU-008', 'RISK-011'), ('RAU-008', 'RISK-013'),
('RAU-009', 'RISK-009'), ('RAU-009', 'RISK-002'), ('RAU-009', 'RISK-014'), ('RAU-009', 'RISK-011'),
('RAU-010', 'RISK-010'), ('RAU-010', 'RISK-002'), ('RAU-010', 'RISK-015'), ('RAU-010', 'RISK-012'),
('RAU-011', 'RISK-009'), ('RAU-011', 'RISK-011'), ('RAU-011', 'RISK-002'),
('RAU-012', 'RISK-016'), ('RAU-012', 'RISK-005'), ('RAU-012', 'RISK-014'), ('RAU-012', 'RISK-012');


-- ============================================================
-- CONTROL → RISK MAPPINGS (MITIGATES)
-- ============================================================

INSERT INTO Control_Risk (control_id, risk_id) VALUES
('CTRL-001', 'RISK-001'), ('CTRL-001', 'RISK-014'),
('CTRL-002', 'RISK-003'),
('CTRL-003', 'RISK-002'),
('CTRL-004', 'RISK-001'), ('CTRL-004', 'RISK-002'),
('CTRL-005', 'RISK-001'), ('CTRL-005', 'RISK-014'),
('CTRL-006', 'RISK-005'),
('CTRL-007', 'RISK-001'), ('CTRL-007', 'RISK-016'), ('CTRL-007', 'RISK-005'),
('CTRL-008', 'RISK-003'),
('CTRL-009', 'RISK-004'),
('CTRL-010', 'RISK-005'),
('CTRL-011', 'RISK-006'),
('CTRL-012', 'RISK-007'),
('CTRL-013', 'RISK-008'),
('CTRL-014', 'RISK-009'),
('CTRL-015', 'RISK-009'),
('CTRL-016', 'RISK-010'), ('CTRL-016', 'RISK-002'),
('CTRL-017', 'RISK-014'),
('CTRL-018', 'RISK-015'),
('CTRL-019', 'RISK-011'),
('CTRL-020', 'RISK-014'), ('CTRL-020', 'RISK-005'),
('CTRL-021', 'RISK-012'),
('CTRL-022', 'RISK-015'),
('CTRL-023', 'RISK-013'),
('CTRL-024', 'RISK-016'), ('CTRL-024', 'RISK-005'),
('CTRL-025', 'RISK-002'), ('CTRL-025', 'RISK-007'), ('CTRL-025', 'RISK-010');


-- ============================================================
-- RAU → CONTROL MAPPINGS
-- ============================================================

INSERT INTO RAU_Control (rau_id, control_id) VALUES
('RAU-001', 'CTRL-001'), ('RAU-001', 'CTRL-002'), ('RAU-001', 'CTRL-003'), ('RAU-001', 'CTRL-004'),
('RAU-001', 'CTRL-005'), ('RAU-001', 'CTRL-006'), ('RAU-001', 'CTRL-007'), ('RAU-001', 'CTRL-017'),
('RAU-001', 'CTRL-018'), ('RAU-001', 'CTRL-019'), ('RAU-001', 'CTRL-020'), ('RAU-001', 'CTRL-021'),
('RAU-001', 'CTRL-022'), ('RAU-001', 'CTRL-023'), ('RAU-001', 'CTRL-025'),
('RAU-002', 'CTRL-001'), ('RAU-002', 'CTRL-003'), ('RAU-002', 'CTRL-004'), ('RAU-002', 'CTRL-005'),
('RAU-002', 'CTRL-007'), ('RAU-002', 'CTRL-017'), ('RAU-002', 'CTRL-018'), ('RAU-002', 'CTRL-019'),
('RAU-002', 'CTRL-020'), ('RAU-002', 'CTRL-025'),
('RAU-003', 'CTRL-002'), ('RAU-003', 'CTRL-008'), ('RAU-003', 'CTRL-017'), ('RAU-003', 'CTRL-021'),
('RAU-003', 'CTRL-023'),
('RAU-004', 'CTRL-009'), ('RAU-004', 'CTRL-006'), ('RAU-004', 'CTRL-019'),
('RAU-005', 'CTRL-006'), ('RAU-005', 'CTRL-010'), ('RAU-005', 'CTRL-019'), ('RAU-005', 'CTRL-020'),
('RAU-006', 'CTRL-011'), ('RAU-006', 'CTRL-021'), ('RAU-006', 'CTRL-017'), ('RAU-006', 'CTRL-001'),
('RAU-007', 'CTRL-012'), ('RAU-007', 'CTRL-021'), ('RAU-007', 'CTRL-018'), ('RAU-007', 'CTRL-022'),
('RAU-008', 'CTRL-013'), ('RAU-008', 'CTRL-019'), ('RAU-008', 'CTRL-020'),
('RAU-009', 'CTRL-014'), ('RAU-009', 'CTRL-015'), ('RAU-009', 'CTRL-019'), ('RAU-009', 'CTRL-020'),
('RAU-010', 'CTRL-016'), ('RAU-010', 'CTRL-025'), ('RAU-010', 'CTRL-018'), ('RAU-010', 'CTRL-022'),
('RAU-011', 'CTRL-014'), ('RAU-011', 'CTRL-015'), ('RAU-011', 'CTRL-019'),
('RAU-012', 'CTRL-007'), ('RAU-012', 'CTRL-024'), ('RAU-012', 'CTRL-017'), ('RAU-012', 'CTRL-020'),
('RAU-012', 'CTRL-021');


-- ============================================================
-- RAU → PROCESS MAPPINGS
-- ============================================================

INSERT INTO RAU_Process (rau_id, process_id) VALUES
('RAU-001', 'PROC-001'),
('RAU-002', 'PROC-002'),
('RAU-003', 'PROC-003'),
('RAU-004', 'PROC-004'),
('RAU-005', 'PROC-005'),
('RAU-006', 'PROC-006'),
('RAU-007', 'PROC-007'),
('RAU-008', 'PROC-008'),
('RAU-009', 'PROC-009'),
('RAU-010', 'PROC-010');


-- ============================================================
-- PROCESS → SERVICE MAPPINGS
-- ============================================================

INSERT INTO Process_Service (process_id, service_id) VALUES
('PROC-001', 'SVC-001'), ('PROC-002', 'SVC-001'), ('PROC-003', 'SVC-001'),
('PROC-004', 'SVC-002'), ('PROC-005', 'SVC-002'),
('PROC-006', 'SVC-003'),
('PROC-007', 'SVC-004'),
('PROC-008', 'SVC-005'),
('PROC-009', 'SVC-006'),
('PROC-010', 'SVC-007');


-- ============================================================
-- CONTROL → MCR MAPPINGS
-- ============================================================

INSERT INTO Control_MCR (control_id, mcr_id) VALUES
('CTRL-007', 'MCR-001'), ('CTRL-024', 'MCR-001'), ('CTRL-024', 'MCR-013'),
('CTRL-009', 'MCR-002'),
('CTRL-002', 'MCR-003'), ('CTRL-008', 'MCR-003'),
('CTRL-017', 'MCR-004'), ('CTRL-025', 'MCR-004'), ('CTRL-012', 'MCR-004'),
('CTRL-004', 'MCR-005'),
('CTRL-014', 'MCR-006'),
('CTRL-019', 'MCR-007'), ('CTRL-020', 'MCR-007'), ('CTRL-021', 'MCR-007'),
('CTRL-022', 'MCR-008'),
('CTRL-013', 'MCR-009'),
('CTRL-015', 'MCR-010'),
('CTRL-019', 'MCR-011'),
('CTRL-009', 'MCR-012'),
('CTRL-021', 'MCR-014');


-- ============================================================
-- MCR → REGULATION MAPPINGS
-- ============================================================

INSERT INTO MCR_Regulation (mcr_id, regulation_id) VALUES
('MCR-001', 1), ('MCR-001', 2),
('MCR-002', 1), ('MCR-002', 2),
('MCR-003', 3),
('MCR-004', 8),
('MCR-005', 6),
('MCR-006', 5),
('MCR-007', 12),
('MCR-008', 9), ('MCR-008', 11),
('MCR-009', 4),
('MCR-010', 9),
('MCR-011', 10),
('MCR-012', 13),
('MCR-013', 1), ('MCR-013', 2),
('MCR-014', 12);


-- ============================================================
-- RAU → THIRD PARTY MAPPINGS
-- ============================================================

INSERT INTO RAU_ThirdParty (rau_id, third_party_name) VALUES
('RAU-001', 'SWIFT'), ('RAU-001', 'FedLine'), ('RAU-001', 'Fircosoft'), ('RAU-001', 'Microsoft Azure'),
('RAU-002', 'FedLine'), ('RAU-002', 'Microsoft Azure'),
('RAU-003', 'Fircosoft'), ('RAU-003', 'LexisNexis Risk Solutions'),
('RAU-004', 'LexisNexis Risk Solutions'), ('RAU-004', 'DocuSign'),
('RAU-005', 'Microsoft Azure'),
('RAU-006', 'SWIFT'),
('RAU-007', 'Microsoft Azure'),
('RAU-008', 'Salesforce'),
('RAU-009', 'Equifax Workforce Solutions'), ('RAU-009', 'DocuSign'),
('RAU-010', 'DTCC'), ('RAU-010', 'SWIFT'),
('RAU-011', 'Equifax Workforce Solutions'), ('RAU-011', 'DocuSign'),
('RAU-012', 'LexisNexis Risk Solutions'), ('RAU-012', 'Fircosoft');


-- ============================================================
-- RAU → RAU DEPENDENCIES
-- ============================================================

INSERT INTO RAU_Dependency (source_rau_id, target_rau_id, relationship_type, description) VALUES
('RAU-001', 'RAU-003', 'HANDS_OFF_TO', 'Wire transfers are handed off to sanctions screening before release'),
('RAU-002', 'RAU-003', 'HANDS_OFF_TO', 'ACH batch payments are screened for sanctions before processing'),
('RAU-001', 'RAU-010', 'HANDS_OFF_TO', 'Wire transfer settlement instructions sent to securities settlement for FX-related payments'),
('RAU-004', 'RAU-005', 'HANDS_OFF_TO', 'Newly onboarded customers are handed off to authentication setup'),
('RAU-012', 'RAU-003', 'HANDS_OFF_TO', 'Fraud detection triggers re-screening of flagged transactions'),
('RAU-009', 'RAU-004', 'HANDS_OFF_TO', 'Approved loan customers require onboarding if not existing bank customers'),
('RAU-001', 'RAU-012', 'HANDS_OFF_TO', 'Wire transactions are monitored by fraud detection'),
('RAU-002', 'RAU-012', 'HANDS_OFF_TO', 'ACH transactions are monitored by fraud detection'),
('RAU-005', 'RAU-012', 'HANDS_OFF_TO', 'Authentication anomalies are escalated to fraud detection'),
('RAU-007', 'RAU-001', 'HANDS_OFF_TO', 'Corporate treasury initiates wire transfers through payment processing'),
('RAU-008', 'RAU-004', 'HANDS_OFF_TO', 'New wealth management clients require onboarding verification'),
('RAU-003', 'RAU-012', 'HANDS_OFF_TO', 'Sanctions screening hits are escalated to fraud investigation when linked to suspicious activity');


-- ============================================================
-- PROCESS MODELS (Sample data for the indexer)
-- ============================================================

INSERT INTO ProcessModel (rau_id, version, file_path, file_hash, status, content_text) VALUES
('RAU-001', 'v2.1', './data/process_models/RAU-001_wire_transfer.md', 'a1b2c3d4e5f6a7b8c9d0e1f2a3b4c5d6', 'Active', 
'''# Wire Transfer Processing - RAU-001

## Overview
This process model describes the end-to-end wire transfer processing for domestic and international payments.

## Step 1: Payment Instruction Receipt
The payment instruction is received from the originating channel (online banking, branch, or corporate treasury system). 
The instruction includes beneficiary details, amount, currency, and any special handling instructions.
- Input from: RAU-007 (Corporate Treasury Services)''');
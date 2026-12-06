-- ============================================================================
-- SECRET AGENT & SPY MISSION MANAGEMENT SYSTEM (AEGIS COMMAND)
-- Normalized Relational MySQL 8.0 Schema & Realistic Fictional Seed Data
-- ============================================================================

CREATE DATABASE IF NOT EXISTS secret_agent_db
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE secret_agent_db;

SET FOREIGN_KEY_CHECKS = 0;

DROP TABLE IF EXISTS intelligence_reports;
DROP TABLE IF EXISTS team_members;
DROP TABLE IF EXISTS teams;
DROP TABLE IF EXISTS equipment;
DROP TABLE IF EXISTS mission_assignments;
DROP TABLE IF EXISTS missions;
DROP TABLE IF EXISTS agent_skills;
DROP TABLE IF EXISTS skills;
DROP TABLE IF EXISTS agents;
DROP TABLE IF EXISTS admin_users;

SET FOREIGN_KEY_CHECKS = 1;

-- 1. Admin Users (Control Room Authentication)
CREATE TABLE admin_users (
    user_id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(64) NOT NULL UNIQUE,
    full_name VARCHAR(120) NOT NULL,
    role VARCHAR(64) NOT NULL DEFAULT 'Director of Operations',
    password_hash VARCHAR(255) NOT NULL,
    last_login DATETIME NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- 2. Agents
CREATE TABLE agents (
    agent_id INT AUTO_INCREMENT PRIMARY KEY,
    codename VARCHAR(64) NOT NULL UNIQUE,
    real_identity VARCHAR(120) NOT NULL,
    contact_details VARCHAR(120) NOT NULL,
    email VARCHAR(120) NOT NULL UNIQUE,
    clearance_level ENUM('Confidential', 'Secret', 'Top Secret', 'Eyes Only') NOT NULL DEFAULT 'Top Secret',
    joining_date DATE NOT NULL,
    status ENUM('Active', 'On Mission', 'Standby', 'Retired', 'MIA') NOT NULL DEFAULT 'Active',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_agents_status (status),
    INDEX idx_agents_codename (codename)
) ENGINE=InnoDB;

-- 3. Skills
CREATE TABLE skills (
    skill_id INT AUTO_INCREMENT PRIMARY KEY,
    skill_name VARCHAR(80) NOT NULL UNIQUE,
    category VARCHAR(60) NOT NULL DEFAULT 'Field Operations',
    description TEXT NOT NULL
) ENGINE=InnoDB;

-- 4. Agent_Skills (Many-to-Many: Agents <-> Skills)
CREATE TABLE agent_skills (
    agent_skill_id INT AUTO_INCREMENT PRIMARY KEY,
    agent_id INT NOT NULL,
    skill_id INT NOT NULL,
    proficiency_level ENUM('Novice', 'Proficient', 'Expert', 'Master') NOT NULL DEFAULT 'Proficient',
    specialization_notes VARCHAR(255) NULL,
    UNIQUE KEY uq_agent_skill (agent_id, skill_id),
    CONSTRAINT fk_agent_skills_agent
        FOREIGN KEY (agent_id) REFERENCES agents(agent_id)
        ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT fk_agent_skills_skill
        FOREIGN KEY (skill_id) REFERENCES skills(skill_id)
        ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB;

-- 5. Missions
CREATE TABLE missions (
    mission_id INT AUTO_INCREMENT PRIMARY KEY,
    mission_code VARCHAR(32) NOT NULL UNIQUE,
    mission_name VARCHAR(150) NOT NULL,
    objectives TEXT NOT NULL,
    location VARCHAR(150) NOT NULL,
    start_date DATE NOT NULL,
    end_date DATE NULL,
    priority ENUM('Low', 'Medium', 'High', 'Critical') NOT NULL DEFAULT 'High',
    status ENUM('Planned', 'Ongoing', 'Completed', 'Aborted', 'Compromised') NOT NULL DEFAULT 'Planned',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_missions_status (status),
    INDEX idx_missions_dates (start_date, end_date)
) ENGINE=InnoDB;

-- 6. Mission_Assignments (Many-to-Many: Missions <-> Agents + Outcomes & History)
CREATE TABLE mission_assignments (
    assignment_id INT AUTO_INCREMENT PRIMARY KEY,
    mission_id INT NOT NULL,
    agent_id INT NOT NULL,
    role_in_mission VARCHAR(100) NOT NULL,
    assigned_date DATE NOT NULL,
    completion_date DATE NULL,
    mission_outcome ENUM('Pending', 'Success', 'Partial Success', 'Failed', 'Aborted') NOT NULL DEFAULT 'Pending',
    performance_rating TINYINT UNSIGNED NULL,
    performance_notes TEXT NULL,
    UNIQUE KEY uq_mission_agent (mission_id, agent_id),
    CONSTRAINT fk_ma_mission
        FOREIGN KEY (mission_id) REFERENCES missions(mission_id)
        ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT fk_ma_agent
        FOREIGN KEY (agent_id) REFERENCES agents(agent_id)
        ON DELETE CASCADE ON UPDATE CASCADE,
    INDEX idx_ma_outcome (mission_outcome)
) ENGINE=InnoDB;

-- 7. Equipment (Gadgets & Tactical Gear)
CREATE TABLE equipment (
    equipment_id INT AUTO_INCREMENT PRIMARY KEY,
    equipment_name VARCHAR(120) NOT NULL,
    serial_number VARCHAR(64) NOT NULL UNIQUE,
    category ENUM('Surveillance', 'Weaponry', 'Comms', 'Cyber', 'Extraction', 'Disguise', 'Medical') NOT NULL,
    condition_status ENUM('Operational', 'Needs Maintenance', 'Damaged', 'Decommissioned') NOT NULL DEFAULT 'Operational',
    availability_status ENUM('Available', 'Assigned', 'In Maintenance', 'Retired') NOT NULL DEFAULT 'Available',
    assigned_agent_id INT NULL,
    assigned_date DATE NULL,
    notes VARCHAR(255) NULL,
    CONSTRAINT fk_equipment_agent
        FOREIGN KEY (assigned_agent_id) REFERENCES agents(agent_id)
        ON DELETE SET NULL ON UPDATE CASCADE,
    INDEX idx_equipment_availability (availability_status)
) ENGINE=InnoDB;

-- 8. Teams
CREATE TABLE teams (
    team_id INT AUTO_INCREMENT PRIMARY KEY,
    team_name VARCHAR(100) NOT NULL UNIQUE,
    team_leader_id INT NULL,
    description TEXT NOT NULL,
    status ENUM('Active', 'Standby', 'Disbanded') NOT NULL DEFAULT 'Active',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_teams_leader
        FOREIGN KEY (team_leader_id) REFERENCES agents(agent_id)
        ON DELETE SET NULL ON UPDATE CASCADE
) ENGINE=InnoDB;

-- 9. Team_Members (Many-to-Many: Teams <-> Agents)
CREATE TABLE team_members (
    team_member_id INT AUTO_INCREMENT PRIMARY KEY,
    team_id INT NOT NULL,
    agent_id INT NOT NULL,
    member_role VARCHAR(80) NOT NULL DEFAULT 'Field Operative',
    joined_date DATE NOT NULL,
    UNIQUE KEY uq_team_agent (team_id, agent_id),
    CONSTRAINT fk_tm_team
        FOREIGN KEY (team_id) REFERENCES teams(team_id)
        ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT fk_tm_agent
        FOREIGN KEY (agent_id) REFERENCES agents(agent_id)
        ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB;

-- 10. Intelligence_Reports
CREATE TABLE intelligence_reports (
    report_id INT AUTO_INCREMENT PRIMARY KEY,
    mission_id INT NOT NULL,
    informant_name VARCHAR(120) NOT NULL,
    informant_contact VARCHAR(120) NOT NULL,
    informant_reliability ENUM('Unverified', 'Low', 'Moderate', 'High', 'Confirmed') NOT NULL DEFAULT 'Moderate',
    report_title VARCHAR(160) NOT NULL,
    report_description TEXT NOT NULL,
    report_date DATE NOT NULL,
    confidentiality_level ENUM('Confidential', 'Secret', 'Top Secret', 'Eyes Only') NOT NULL DEFAULT 'Secret',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_reports_mission
        FOREIGN KEY (mission_id) REFERENCES missions(mission_id)
        ON DELETE CASCADE ON UPDATE CASCADE,
    INDEX idx_reports_confidentiality (confidentiality_level),
    INDEX idx_reports_date (report_date)
) ENGINE=InnoDB;

-- ============================================================================
-- SEED DATA (Realistic Fictional Intelligence Records)
-- ============================================================================

-- Default Admin (password: AegisCommand@2026)
INSERT INTO admin_users (username, full_name, role, password_hash) VALUES
('director', 'Evelyn Vance', 'Director of Clandestine Operations',
 'pbkdf2:sha256:1000000$502SDm2zZMiPeqVp$643cdeed4b30b6c425f523230469abcaa522e61d70a86d42d2ad419e67b09b0e');

-- 12 Fictional Agents
INSERT INTO agents (agent_id, codename, real_identity, contact_details, email, clearance_level, joining_date, status) VALUES
(1,  'SPECTRE-01',  'Julian Mercer',       '+44-20-7946-0112', 'j.mercer@aegis-intel.org',     'Eyes Only',    '2019-03-14', 'On Mission'),
(2,  'VALKYRIE',    'Elena Rostova',       '+41-44-580-1190',  'e.rostova@aegis-intel.org',    'Eyes Only',    '2020-07-02', 'On Mission'),
(3,  'CIPHER',      'Marcus Lin',          '+65-6789-4410',    'm.lin@aegis-intel.org',        'Top Secret',   '2021-01-19', 'Active'),
(4,  'NIGHTFALL',   'Darius Kael',         '+49-30-5550-2911', 'd.kael@aegis-intel.org',       'Top Secret',   '2018-11-08', 'On Mission'),
(5,  'MIRAGE',      'Sofia Al-Mansoor',    '+971-4-512-9034',  's.almansoor@aegis-intel.org',  'Top Secret',   '2022-04-25', 'Active'),
(6,  'IRONCLAD',    'Viktor Sorensen',     '+47-21-984-300',   'v.sorensen@aegis-intel.org',   'Secret',       '2020-09-12', 'Standby'),
(7,  'ECHO-7',      'Nadia Moreau',        '+33-1-8626-7710',  'n.moreau@aegis-intel.org',     'Top Secret',   '2021-06-30', 'On Mission'),
(8,  'PHANTOM',     'Rafael Ortega',       '+34-91-787-3320',  'r.ortega@aegis-intel.org',     'Secret',       '2023-02-11', 'Active'),
(9,  'ORACLE',      'Dr. Priya Nair',      '+91-11-4090-8821', 'p.nair@aegis-intel.org',       'Eyes Only',    '2019-08-21', 'Active'),
(10, 'FROSTBITE',   'Henrik Lindqvist',    '+46-8-5012-4490',  'h.lindqvist@aegis-intel.org',  'Secret',       '2022-10-03', 'On Mission'),
(11, 'KESTREL',     'Claire Beaumont',     '+32-2-808-6542',   'c.beaumont@aegis-intel.org',   'Confidential', '2024-01-15', 'Standby'),
(12, 'GHOST-9',     'Arthur Pendelton',    '+1-202-555-0194',  'a.pendelton@aegis-intel.org',  'Eyes Only',    '2014-05-09', 'Retired');

-- 12 Skills
INSERT INTO skills (skill_id, skill_name, category, description) VALUES
(1,  'Cyber Intrusion & SIGINT',      'Cyber',            'Zero-day network penetration, air-gapped extraction, and encrypted signals interception.'),
(2,  'Deep Cover & Social Engineering','Human Intelligence','Long-term identity fabrication, elicitation, and asset recruitment under hostile scrutiny.'),
(3,  'Close Quarters Combat',         'Tactical',         'Unarmed neutralization, tactical breaching, and high-risk close protection.'),
(4,  'Cryptanalysis',                 'Cyber',            'Decryption of hardened diplomatic ciphers, satellite telemetry, and darknet relays.'),
(5,  'Counter-Surveillance',          'Field Operations', 'Detection and evasion of physical tailing teams, RF sweeps, and optical tracking.'),
(6,  'High-Altitude Extraction',      'Extraction',       'HALO insertion, maritime exfiltration, and emergency extraction under fire.'),
(7,  'Multilingual Fluency',          'Intelligence',     'Native-level command of Mandarin, Russian, Arabic, French, and regional dialects.'),
(8,  'Precision Marksmanship',        'Tactical',         'Long-range ballistic overwatch and suppressed tactical engagement.'),
(9,  'Forensic Chemistry & Toxicology','Technical',       'Rapid chemical trace identification, counter-toxins, and micro-sample synthesis.'),
(10, 'Urban Reconnaissance',          'Field Operations', 'Micro-drone deployment, covert acoustic bugging, and blind-spot mapping.'),
(11, 'Financial Forensics',           'Intelligence',     'Tracing shell networks, sovereign bond laundering, and illicit crypto ledgers.'),
(12, 'Vehicular Evasion',             'Extraction',       'Defensive and offensive pursuit driving across urban and alpine terrain.');

-- Agent_Skills Mappings
INSERT INTO agent_skills (agent_id, skill_id, proficiency_level, specialization_notes) VALUES
(1,  2, 'Master',     'Lead deep-cover operative across Eastern Europe'),
(1,  5, 'Expert',     'Specializes in hostile urban countersurveillance'),
(1,  3, 'Expert',     'Former special reconnaissance instructor'),
(2,  3, 'Master',     'Close-protection & tactical infiltration specialist'),
(2,  8, 'Expert',     'Alpine & urban overwatch qualified'),
(2,  12,'Expert',     'Armored pursuit & counter-ambush driver'),
(3,  1, 'Master',     'SCADA & satellite uplink penetration'),
(3,  4, 'Master',     'Quantum-resistant cipher cryptanalysis'),
(4,  5, 'Master',     'Ghost protocol extraction planner'),
(4,  6, 'Expert',     'Arctic & maritime covert exfiltration'),
(5,  2, 'Expert',     'Diplomatic & financial cover identities'),
(5,  7, 'Master',     'Fluent in Arabic, French, Farsi, and English'),
(6,  3, 'Expert',     'Heavy breaching and VIP extraction'),
(6,  6, 'Proficient', 'Maritime boarding operations'),
(7,  10,'Master',     'Micro-UAV swarm & acoustic telemetry'),
(7,  7, 'Expert',     'Fluent in French, German, and Russian'),
(8,  10,'Expert',     'Night-vision perimeter infiltration'),
(8,  12,'Proficient', 'Urban motorcycle & EV evasion'),
(9,  4, 'Expert',     'Signals metadata & pattern correlation'),
(9,  11,'Master',     'Shell-company and sovereign ledger tracing'),
(9,  9, 'Proficient', 'Radiological & chemical signature analysis'),
(10, 6, 'Master',     'Sub-zero reconnaissance & ice-shelf insertion'),
(10, 8, 'Expert',     'Extreme cold-weather precision rifleman'),
(11, 11,'Proficient', 'OSINT & corporate registry auditing'),
(12, 2, 'Master',     'Legacy Cold-War asset network handler');

-- 10 Missions (Mix of Ongoing, Planned, Completed, Aborted)
INSERT INTO missions (mission_id, mission_code, mission_name, objectives, location, start_date, end_date, priority, status) VALUES
(1,  'OP-GLASS-VIPER',   'Operation Glass Viper',
 'Infiltrate the Zurich private bullion summit, clone the encrypted ledger server, and identify the syndicate financier.',
 'Zurich, Switzerland', '2026-10-15', '2026-12-20', 'Critical', 'Ongoing'),
(2,  'OP-ARCTIC-ECHO',   'Operation Arctic Echo',
 'Locate and neutralize an unlicensed polar relay buoy broadcasting spoofed naval telemetry in the Barents Sea.',
 'Svalbard Archipelago, Norway', '2026-11-02', '2026-12-28', 'High', 'Ongoing'),
(3,  'OP-VELVET-KEY',    'Operation Velvet Key',
 'Recruit a disgruntled consular cipher clerk in Vienna and exfiltrate diplomatic courier microdrives.',
 'Vienna, Austria', '2026-11-18', '2027-01-10', 'High', 'Ongoing'),
(4,  'OP-SILENT-LOTUS',  'Operation Silent Lotus',
 'Conduct deep packet inspection on a compromised undersea cable landing station and deploy counter-implants.',
 'Singapore', '2026-12-18', '2027-02-05', 'Critical', 'Planned'),
(5,  'OP-SAND-ORACLE',   'Operation Sand Oracle',
 'Track arms-broker shell transfers through Dubai free-zone logistics hubs prior to the Q1 maritime convoy.',
 'Dubai, UAE', '2027-01-05', '2027-02-20', 'Medium', 'Planned'),
(6,  'OP-IRON-CURTAIN',  'Operation Iron Meridian',
 'Intercept rogue centrifuge firmware blueprints before handoff at the Prague rail terminal.',
 'Prague, Czech Republic', '2026-04-10', '2026-06-18', 'Critical', 'Completed'),
(7,  'OP-CRIMSON-TIDE',  'Operation Crimson Tide',
 'Extract compromised deep-cover asset codenamed KINGFISHER from Marseille harbor under hostile surveillance.',
 'Marseille, France', '2026-06-22', '2026-07-14', 'Critical', 'Completed'),
(8,  'OP-BLACK-CEDAR',   'Operation Black Cedar',
 'Plant acoustic and RF monitoring relays inside an illicit maritime satellite ground station.',
 'Lisbon, Portugal', '2026-07-29', '2026-09-03', 'High', 'Completed'),
(9,  'OP-AMBER-SHADOW',  'Operation Amber Shadow',
 'Recover stolen biometric prototype drives from an auction syndicate in Milan.',
 'Milan, Italy', '2026-08-14', '2026-09-25', 'High', 'Completed'),
(10, 'OP-RED-HORIZON',   'Operation Red Horizon',
 'Covert embassy server extraction; aborted due to unscheduled host-nation security sweep.',
 'Bucharest, Romania', '2026-02-04', '2026-02-21', 'Medium', 'Aborted');

-- Mission_Assignments (Multiple agents per mission + historical outcomes)
INSERT INTO mission_assignments (mission_id, agent_id, role_in_mission, assigned_date, completion_date, mission_outcome, performance_rating, performance_notes) VALUES
-- Ongoing Missions
(1, 1,  'Mission Lead / Undercover Envoy', '2026-10-15', NULL, 'Pending', NULL, 'Inserted under Swiss banking consultant cover.'),
(1, 3,  'Remote Cyber Payload Specialist', '2026-10-15', NULL, 'Pending', NULL, 'Prepared air-gap USB bridge and firmware hook.'),
(1, 9,  'Financial Ledger Analyst',        '2026-10-18', NULL, 'Pending', NULL, 'Cross-referencing shell holdings in real time.'),
(2, 10, 'Arctic Insertion Lead',           '2026-11-02', NULL, 'Pending', NULL, 'Deployed via icebreaker reconnaissance zodiac.'),
(2, 4,  'Counter-Surveillance & Exfil',    '2026-11-02', NULL, 'Pending', NULL, 'Maintaining encrypted sat-relay overwatch.'),
(3, 2,  'Field Security & Overwatch',      '2026-11-18', NULL, 'Pending', NULL, 'Monitoring diplomatic quarter chokepoints.'),
(3, 7,  'Acoustic & Drone Recon',          '2026-11-18', NULL, 'Pending', NULL, 'Mapped courier dead-drop timings.'),
-- Planned Missions
(4, 3,  'Lead Cyber Operator',             '2026-12-01', NULL, 'Pending', NULL, 'Pre-staging hardware tap kits.'),
(4, 5,  'Covert Liaison Officer',          '2026-12-01', NULL, 'Pending', NULL, 'Coordinating port authority access cover.'),
(5, 5,  'Asset Handler',                   '2026-12-04', NULL, 'Pending', NULL, 'Establishing Dubai trade-expo cover.'),
(5, 8,  'Urban Recon Operative',           '2026-12-04', NULL, 'Pending', NULL, 'Surveying warehouse CCTV blind spots.'),
-- Completed Missions (History)
(6, 1,  'Lead Interceptor',                '2026-04-10', '2026-06-18', 'Success', 10, 'Recovered full encrypted drive without triggering terminal lockdown.'),
(6, 2,  'Tactical Overwatch & Extraction', '2026-04-10', '2026-06-18', 'Success',  9, 'Neutralized two hostile tailing operatives cleanly.'),
(6, 3,  'Firmware Decryption Lead',        '2026-04-12', '2026-06-18', 'Success', 10, 'Cracked dual-layer hardware key within 4 hours of capture.'),
(7, 4,  'Extraction Commander',            '2026-06-22', '2026-07-14', 'Success',  9, 'Executed maritime night exfiltration during harbor fog window.'),
(7, 6,  'Close Protection Specialist',     '2026-06-22', '2026-07-14', 'Success',  9, 'Secured asset KINGFISHER through three checkpoints.'),
(7, 2,  'Pursuit & Evasion Driver',        '2026-06-22', '2026-07-14', 'Success', 10, 'Evaded hostile pursuit vehicles along coastal highway.'),
(8, 7,  'RF & Acoustic Implantation',      '2026-07-29', '2026-09-03', 'Success',  9, 'Deployed 4 micro-relays with zero RF leakage.'),
(8, 8,  'Perimeter Penetration',           '2026-07-29', '2026-09-03', 'Partial Success', 8, 'Primary relay placed; secondary junction skipped due to guard rotation.'),
(9, 1,  'Auction Cover Operative',         '2026-08-14', '2026-09-25', 'Success',  9, 'Outbid syndicate proxy and swapped biometric prototype seamlessly.'),
(9, 5,  'Negotiation & Cover Support',     '2026-08-14', '2026-09-25', 'Success',  9, 'Maintained cover identity under intense syndicate vetting.'),
(9, 9,  'Biometric Verification Analyst',  '2026-08-15', '2026-09-25', 'Success', 10, 'Confirmed drive hardware authenticity prior to exfiltration.'),
-- Aborted Mission (History)
(10, 4, 'Infiltration Lead',               '2026-02-04', '2026-02-21', 'Aborted',  8, 'Executed clean zero-compromise abort when host counter-intel sweep began.'),
(10, 7, 'Signals Recon Support',           '2026-02-04', '2026-02-21', 'Aborted',  8, 'Intercepted sweep order 22 minutes early, preventing agent exposure.');

-- 12 Equipment / Gadgets
INSERT INTO equipment (equipment_name, serial_number, category, condition_status, availability_status, assigned_agent_id, assigned_date, notes) VALUES
('Kestrel Micro-UAV Recon Drone',     'EQ-UAV-9012', 'Surveillance', 'Operational',       'Assigned',       7,    '2026-11-15', 'Whisper-rotor thermal & optical micro-drone.'),
('Vortex Quantum Burst Transceiver',  'EQ-COM-4410', 'Comms',        'Operational',       'Assigned',       4,    '2026-11-01', 'Low-probability-of-intercept burst satcom terminal.'),
('Spectre Air-Gap USB Keylogger',     'EQ-CYB-7731', 'Cyber',        'Operational',       'Assigned',       3,    '2026-10-14', 'Hardware bridge with self-wiping volatile flash.'),
('Chronos Laser Acoustic Mic',        'EQ-SUR-2189', 'Surveillance', 'Operational',       'Available',      NULL, NULL,         'Window vibration demodulator up to 400m range.'),
('Aegis Graphene Kevlar Vest Mk-IV',  'EQ-TAC-5504', 'Weaponry',     'Operational',       'Assigned',       2,    '2026-11-17', 'Concealable ballistic weave under tailored outerwear.'),
('Phantom Biometric Spoof Mask Kit',  'EQ-DIS-3308', 'Disguise',     'Operational',       'Assigned',       1,    '2026-10-12', 'Silicone prosthetic & retinal-pattern contact lenses.'),
('Polaris Sub-Zero Rebreather',       'EQ-EXT-6120', 'Extraction',   'Operational',       'Assigned',       10,   '2026-10-30', 'Closed-circuit cold-water dive unit.'),
('Helios Auto-Injector Medkit',       'EQ-MED-1045', 'Medical',      'Operational',       'Available',      NULL, NULL,         'Broad-spectrum neurotoxin & trauma stabilizer kit.'),
('Obsidian RFID & NFC Cloner Pro',    'EQ-CYB-8840', 'Cyber',        'Operational',       'Available',      NULL, NULL,         'Long-range smartcard emulator for facility access.'),
('Nighthawk Suppressed Carbine Kit',  'EQ-WPN-2093', 'Weaponry',     'Needs Maintenance', 'In Maintenance', NULL, NULL,         'Subsonic baffle assembly scheduled for ultrasonic clean.'),
('Zephyr Grappling Micro-Winch',      'EQ-EXT-7411', 'Extraction',   'Operational',       'Available',      NULL, NULL,         'Carbon-nanotube line rated to 180kg silent ascent.'),
('Mirage Cellular IMSI Catcher',      'EQ-COM-9905', 'Comms',        'Operational',       'Available',      NULL, NULL,         'Portable tactical base station for encrypted intercepts.');

-- 4 Teams
INSERT INTO teams (team_id, team_name, team_leader_id, description, status) VALUES
(1, 'Task Force Vanguard',  1, 'Premier clandestine deep-cover and high-stakes asset recovery unit.', 'Active'),
(2, 'Ghostwire Cyber Cell', 3, 'Offensive cyber intrusion, cryptanalysis, and signals intelligence unit.', 'Active'),
(3, 'Polaris Strike Group', 10,'Extreme-environment reconnaissance and maritime/arctic extraction squad.', 'Active'),
(4, 'Shadow Recon Unit',    7, 'Urban surveillance, acoustic implantation, and diplomatic quarter monitoring.', 'Standby');

-- Team_Members
INSERT INTO team_members (team_id, agent_id, member_role, joined_date) VALUES
(1, 1,  'Team Leader',              '2022-01-10'),
(1, 2,  'Tactical Overwatch Lead',  '2022-01-15'),
(1, 5,  'Covert Liaison & Handler', '2023-03-01'),
(1, 6,  'Close Protection Officer', '2022-08-20'),
(2, 3,  'Team Leader',              '2022-05-12'),
(2, 9,  'Forensic & Crypto Analyst','2022-06-01'),
(2, 11, 'OSINT Intelligence Analyst','2024-02-01'),
(3, 10, 'Team Leader',              '2023-01-09'),
(3, 4,  'Extraction Specialist',    '2023-01-09'),
(3, 6,  'Assault Support',          '2023-04-14'),
(4, 7,  'Team Leader',              '2023-07-01'),
(4, 8,  'Perimeter Recon Operative','2023-07-05');

-- 12 Intelligence_Reports
INSERT INTO intelligence_reports (mission_id, informant_name, informant_contact, informant_reliability, report_title, report_description, report_date, confidentiality_level) VALUES
(1,  'Asset SILVERFOX',     'Encrypted Dead-Drop #Z-44', 'Confirmed',
 'Bullion Summit Vault Server Schedule',
 'Vault ledger synchronization occurs daily between 02:15 and 02:40 CET on an isolated VLAN inside sub-level 3.',
 '2026-10-19', 'Eyes Only'),
(1,  'Informant L. Hartmann', 'Signal Alias: @zurich_oak', 'High',
 'Syndicate Financier Arrival Manifest',
 'Private charter tail HB-JVR landed at Zurich Airport carrying two unidentified delegates carrying diplomatic pouches.',
 '2026-11-04', 'Top Secret'),
(2,  'Captain K. Solberg',  'Maritime VHF Relay 16B',    'High',
 'Anomalous AIS Spoofing Sector 7',
 'Three trawlers observed lingering near submerged buoy coordinates 77.4N 18.2E emitting pulsed L-band bursts.',
 '2026-11-08', 'Secret'),
(2,  'Watcher NORDRIFT',    'Burst Code: NRD-882',       'Moderate',
 'Ice Patrol Frequency Shift',
 'Hostile patrol helicopter flights shifted to encrypted UHF hop pattern every 6 hours.',
 '2026-11-22', 'Top Secret'),
(3,  'Asset NIGHTINGALE',   'Vienna Opera Box #14 Drop', 'Confirmed',
 'Courier Microdrive Rotation Roster',
 'Consular clerk rotates Tuesday and Friday evenings via Karlsplatz underpass without armed escort.',
 '2026-11-21', 'Eyes Only'),
(3,  'Informant V. Novak',  'Burner Matrix #4401',       'Moderate',
 'Counter-Intel Sweep Rumors',
 'Embassy security attache ordered unscheduled badge audit for all third-floor administrative staff.',
 '2026-12-01', 'Top Secret'),
(4,  'Asset CORAL',         'Tor Onion Relay #91a',      'High',
 'Landing Station Maintenance Window',
 'Scheduled fiber splice maintenance window opens December 21 at 01:00 SGT with reduced on-site engineering staff.',
 '2026-11-29', 'Top Secret'),
(5,  'Informant Al-Tariq',  'Sat-Phone +8816-314-009',   'Moderate',
 'Dubai Free-Zone Container Manifest',
 'Six mislabeled industrial generator crates linked to shell entity Meridian Logistics Ltd.',
 '2026-12-03', 'Secret'),
(6,  'Asset PRAGUE-BLUE',   'Analog Shortwave 6840 kHz', 'Confirmed',
 'Centrifuge Firmware Handoff Time',
 'Courier confirmed rail platform 4B exchange at 23:40 local; firmware stored on hardware-encrypted SSD.',
 '2026-05-14', 'Eyes Only'),
(7,  'Informant M. Laurent','Marseille Pier 9 Café',     'High',
 'Harbor Patrol Blind Spot Timing',
 'Coastguard radar sweeps skip eastern breakwater cove for 9-minute intervals during commercial ferry docking.',
 '2026-07-02', 'Top Secret'),
(8,  'Asset TAGUS',         'Proton Dead-Drop #PT-09',   'High',
 'Ground Station Guard Shift Change',
 'Night shift perimeter guards swap at 00:00 and 04:00 WEST; northern fence motion sensor disabled for repairs.',
 '2026-08-11', 'Secret'),
(9,  'Informant G. Bellini','Milan Galleria Locker 18',  'Confirmed',
 'Syndicate Biometric Auction Venue',
 'Auction relocated from Palazzo Brera annex to private industrial loft in Porta Nuova district.',
 '2026-09-02', 'Confidential');

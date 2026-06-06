USE grc_copilot
GO
-- ============================================================
-- NODE TABLES
-- ============================================================

CREATE TABLE RAU (
    rau_id VARCHAR(20) PRIMARY KEY,
    rau_name VARCHAR(200) NOT NULL,
    business_unit VARCHAR(100),
    owner VARCHAR(100),
    description VARCHAR(MAX),
    criticality VARCHAR(20),       -- High, Medium, Low
    service_name VARCHAR(100),
    created_date DATETIME DEFAULT GETDATE(),
    updated_date DATETIME DEFAULT GETDATE()
);

CREATE TABLE Risk (
    risk_id VARCHAR(20) PRIMARY KEY,
    risk_name VARCHAR(200) NOT NULL,
    description VARCHAR(MAX),
    category VARCHAR(50),          -- Operational, Compliance, Financial, etc.
    inherent_rating VARCHAR(20),   -- High, Medium, Low
    created_date DATETIME DEFAULT GETDATE()
);

CREATE TABLE Control (
    control_id VARCHAR(20) PRIMARY KEY,
    control_name VARCHAR(200) NOT NULL,
    description VARCHAR(MAX),
    control_type VARCHAR(50),      -- Preventive, Detective, Corrective
    is_automated BIT DEFAULT 0,
    frequency VARCHAR(50),         -- Daily, Weekly, Monthly, Quarterly, Annual
    created_date DATETIME DEFAULT GETDATE()
);

CREATE TABLE Process (
    process_id VARCHAR(20) PRIMARY KEY,
    process_name VARCHAR(200) NOT NULL,
    description VARCHAR(MAX),
    service_id VARCHAR(20),        -- FK to Service
    created_date DATETIME DEFAULT GETDATE()
);

CREATE TABLE Service (
    service_id VARCHAR(20) PRIMARY KEY,
    service_name VARCHAR(200) NOT NULL,
    description VARCHAR(MAX),
    created_date DATETIME DEFAULT GETDATE()
);

CREATE TABLE MCR (
    mcr_id VARCHAR(20) PRIMARY KEY,
    mcr_name VARCHAR(200) NOT NULL,
    requirement TEXT,
    description VARCHAR(MAX),
    created_date DATETIME DEFAULT GETDATE()
);

CREATE TABLE Regulation (
    regulation_id INT IDENTITY PRIMARY KEY,
    regulation_name VARCHAR(200) UNIQUE NOT NULL,
    description VARCHAR(MAX),
    regulator VARCHAR(100),
    effective_date DATE,
    created_date DATETIME DEFAULT GETDATE()
);

CREATE TABLE ThirdParty (
    third_party_name VARCHAR(200) PRIMARY KEY,
    service_provided VARCHAR(MAX),
    criticality VARCHAR(20),
    created_date DATETIME DEFAULT GETDATE()
);


-- ============================================================
-- RELATIONSHIP (EDGE) TABLES
-- ============================================================

-- RAU → Risk
CREATE TABLE RAU_Risk (
    id INT IDENTITY PRIMARY KEY,
    rau_id VARCHAR(20) NOT NULL REFERENCES RAU(rau_id),
    risk_id VARCHAR(20) NOT NULL REFERENCES Risk(risk_id),
    created_date DATETIME DEFAULT GETDATE(),
    CONSTRAINT UQ_RAU_Risk UNIQUE (rau_id, risk_id)
);

-- Control → Risk (mitigates)
CREATE TABLE Control_Risk (
    id INT IDENTITY PRIMARY KEY,
    control_id VARCHAR(20) NOT NULL REFERENCES Control(control_id),
    risk_id VARCHAR(20) NOT NULL REFERENCES Risk(risk_id),
    created_date DATETIME DEFAULT GETDATE(),
    CONSTRAINT UQ_Control_Risk UNIQUE (control_id, risk_id)
);

-- RAU → Control (protected by)
CREATE TABLE RAU_Control (
    id INT IDENTITY PRIMARY KEY,
    rau_id VARCHAR(20) NOT NULL REFERENCES RAU(rau_id),
    control_id VARCHAR(20) NOT NULL REFERENCES Control(control_id),
    created_date DATETIME DEFAULT GETDATE(),
    CONSTRAINT UQ_RAU_Control UNIQUE (rau_id, control_id)
);

-- RAU → Process
CREATE TABLE RAU_Process (
    id INT IDENTITY PRIMARY KEY,
    rau_id VARCHAR(20) NOT NULL REFERENCES RAU(rau_id),
    process_id VARCHAR(20) NOT NULL REFERENCES Process(process_id),
    created_date DATETIME DEFAULT GETDATE(),
    CONSTRAINT UQ_RAU_Process UNIQUE (rau_id, process_id)
);

-- Process → Service
CREATE TABLE Process_Service (
    id INT IDENTITY PRIMARY KEY,
    process_id VARCHAR(20) NOT NULL REFERENCES Process(process_id),
    service_id VARCHAR(20) NOT NULL REFERENCES Service(service_id),
    created_date DATETIME DEFAULT GETDATE(),
    CONSTRAINT UQ_Process_Service UNIQUE (process_id, service_id)
);

-- Control → MCR (satisfies)
CREATE TABLE Control_MCR (
    id INT IDENTITY PRIMARY KEY,
    control_id VARCHAR(20) NOT NULL REFERENCES Control(control_id),
    mcr_id VARCHAR(20) NOT NULL REFERENCES MCR(mcr_id),
    created_date DATETIME DEFAULT GETDATE(),
    CONSTRAINT UQ_Control_MCR UNIQUE (control_id, mcr_id)
);

-- MCR → Regulation (derived from)
CREATE TABLE MCR_Regulation (
    id INT IDENTITY PRIMARY KEY,
    mcr_id VARCHAR(20) NOT NULL REFERENCES MCR(mcr_id),
    regulation_id INT NOT NULL REFERENCES Regulation(regulation_id),
    created_date DATETIME DEFAULT GETDATE(),
    CONSTRAINT UQ_MCR_Regulation UNIQUE (mcr_id, regulation_id)
);

-- RAU → ThirdParty (involves)
CREATE TABLE RAU_ThirdParty (
    id INT IDENTITY PRIMARY KEY,
    rau_id VARCHAR(20) NOT NULL REFERENCES RAU(rau_id),
    third_party_name VARCHAR(200) NOT NULL REFERENCES ThirdParty(third_party_name),
    created_date DATETIME DEFAULT GETDATE(),
    CONSTRAINT UQ_RAU_ThirdParty UNIQUE (rau_id, third_party_name)
);

-- RAU → RAU dependencies
CREATE TABLE RAU_Dependency (
    id INT IDENTITY PRIMARY KEY,
    source_rau_id VARCHAR(20) NOT NULL REFERENCES RAU(rau_id),
    target_rau_id VARCHAR(20) NOT NULL REFERENCES RAU(rau_id),
    relationship_type VARCHAR(50) NOT NULL,  -- 'HANDS_OFF_TO', 'RECEIVES_INPUT_FROM'
    description VARCHAR(MAX),
    created_date DATETIME DEFAULT GETDATE(),
    CONSTRAINT UQ_RAU_Dependency UNIQUE (source_rau_id, target_rau_id, relationship_type)
);


-- ============================================================
-- INDEXES FOR PERFORMANCE
-- ============================================================

CREATE INDEX IX_RAU_Risk_RAU ON RAU_Risk(rau_id);
CREATE INDEX IX_RAU_Risk_Risk ON RAU_Risk(risk_id);
CREATE INDEX IX_Control_Risk_Control ON Control_Risk(control_id);
CREATE INDEX IX_Control_Risk_Risk ON Control_Risk(risk_id);
CREATE INDEX IX_RAU_Control_RAU ON RAU_Control(rau_id);
CREATE INDEX IX_RAU_Control_Control ON RAU_Control(control_id);
CREATE INDEX IX_RAU_Process_RAU ON RAU_Process(rau_id);
CREATE INDEX IX_Control_MCR_Control ON Control_MCR(control_id);
CREATE INDEX IX_Control_MCR_MCR ON Control_MCR(mcr_id);
CREATE INDEX IX_MCR_Regulation_MCR ON MCR_Regulation(mcr_id);
CREATE INDEX IX_RAU_ThirdParty_RAU ON RAU_ThirdParty(rau_id);
CREATE INDEX IX_RAU_Dependency_Source ON RAU_Dependency(source_rau_id);
CREATE INDEX IX_RAU_Dependency_Target ON RAU_Dependency(target_rau_id);

-- ============================================================
-- PROCESS MODEL TRACKING
-- Tracks the markdown files extracted from PDFs
-- ============================================================

CREATE TABLE ProcessModel (
    model_id INT IDENTITY PRIMARY KEY,
    rau_id VARCHAR(20) NOT NULL REFERENCES RAU(rau_id),
    version VARCHAR(20),
    file_path VARCHAR(500) NOT NULL,
    file_hash VARCHAR(64),              -- SHA-256 for change detection
    status VARCHAR(20) DEFAULT 'Active', -- Active, Superseded, Draft
    approved_by VARCHAR(100),
    approval_date DATE,
    last_updated DATETIME DEFAULT GETDATE(),
    content_text VARCHAR(MAX),          -- Full extracted text
    created_date DATETIME DEFAULT GETDATE()
);

CREATE INDEX IX_ProcessModel_RAU ON ProcessModel(rau_id);
CREATE INDEX IX_ProcessModel_Status ON ProcessModel(status);


-- ============================================================
-- PROCESS STEPS (EXTRACTED FROM MARKDOWN)
-- Structured representation of each step in the process model
-- ============================================================

CREATE TABLE ProcessStep (
    step_id INT IDENTITY PRIMARY KEY,
    model_id INT NOT NULL REFERENCES ProcessModel(model_id),
    rau_id VARCHAR(20) NOT NULL REFERENCES RAU(rau_id),
    step_number INT NOT NULL,
    step_name VARCHAR(200),
    description VARCHAR(MAX),
    heading_context VARCHAR(200),        -- The section heading this step falls under
    input_from_rau VARCHAR(20),          -- Upstream RAU reference
    handoff_to_rau VARCHAR(20),          -- Downstream RAU reference
    system_used VARCHAR(100),
    third_party_involved VARCHAR(200),
    control_ids VARCHAR(500),            -- Comma-separated control IDs mentioned
    risk_ids VARCHAR(500),               -- Comma-separated risk IDs mentioned
    estimated_duration VARCHAR(50),
    sla_requirement VARCHAR(100),
    created_date DATETIME DEFAULT GETDATE()
);

CREATE INDEX IX_ProcessStep_RAU ON ProcessStep(rau_id);
CREATE INDEX IX_ProcessStep_Model ON ProcessStep(model_id);
CREATE INDEX IX_ProcessStep_Number ON ProcessStep(rau_id, step_number);


-- ============================================================
-- CONVERSATION MEMORY
-- Stores copilot conversation history for context
-- ============================================================

CREATE TABLE Conversation (
    conversation_id INT IDENTITY PRIMARY KEY,
    user_id VARCHAR(100) NOT NULL,
    session_id VARCHAR(100) NOT NULL,
    started_at DATETIME DEFAULT GETDATE(),
    ended_at DATETIME,
    last_rau_discussed VARCHAR(20) REFERENCES RAU(rau_id),
    message_count INT DEFAULT 0,
    is_active BIT DEFAULT 1
);

CREATE INDEX IX_Conversation_User ON Conversation(user_id);
CREATE INDEX IX_Conversation_Session ON Conversation(session_id);


CREATE TABLE ConversationMessage (
    message_id INT IDENTITY PRIMARY KEY,
    conversation_id INT NOT NULL REFERENCES Conversation(conversation_id),
    role VARCHAR(20) NOT NULL,           -- 'user', 'assistant', 'system'
    message_text VARCHAR(MAX) NOT NULL,
    intent_classified VARCHAR(50),        -- Which RetrievalIntent was identified
    entities_extracted VARCHAR(MAX),      -- JSON: {rau_id, risk_id, control_id, ...}
    retrieval_sources VARCHAR(MAX),       -- Which stores were used (SQL, Vector, BM25)
    llm_model_used VARCHAR(50),
    tokens_used INT,
    response_time_ms INT,
    user_feedback VARCHAR(20),            -- 'Helpful', 'Not Helpful', 'Flagged'
    feedback_comment VARCHAR(MAX),
    created_at DATETIME DEFAULT GETDATE()
);

CREATE INDEX IX_Message_Conversation ON ConversationMessage(conversation_id);
CREATE INDEX IX_Message_Created ON ConversationMessage(created_at);


-- ============================================================
-- EMBEDDING CACHE (OPTIONAL BUT RECOMMENDED)
-- Tracks what's been embedded so you can do incremental updates
-- ============================================================

CREATE TABLE EmbeddingIndex (
    id INT IDENTITY PRIMARY KEY,
    entity_type VARCHAR(50) NOT NULL,     -- 'RAU', 'Control', 'Risk', 'ProcessModel', 'ProcessStep'
    entity_id VARCHAR(100) NOT NULL,      -- rau_id, control_id, model_id, step_id
    chroma_collection VARCHAR(100),       -- Which ChromaDB collection
    chroma_doc_id VARCHAR(200),           -- The ID in ChromaDB
    source_hash VARCHAR(64),              -- Hash of source data for change detection
    embedded_at DATETIME DEFAULT GETDATE(),
    is_current BIT DEFAULT 1,
    CONSTRAINT UQ_EmbeddingIndex UNIQUE (entity_type, entity_id, chroma_collection)
);

CREATE INDEX IX_Embedding_Type ON EmbeddingIndex(entity_type, entity_id);


-- ============================================================
-- AUDIT LOG (COMPLIANCE REQUIREMENT)
-- Every copilot interaction must be auditable
-- ============================================================

CREATE TABLE AuditLog (
    log_id BIGINT IDENTITY PRIMARY KEY,
    timestamp DATETIME DEFAULT GETDATE(),
    user_id VARCHAR(100) NOT NULL,
    session_id VARCHAR(100),
    conversation_id INT REFERENCES Conversation(conversation_id),
    action_type VARCHAR(50) NOT NULL,     -- 'Query', 'IntentClassification', 'Retrieval', 'Response'
    action_detail VARCHAR(MAX),           -- What was asked/done
    agent_used VARCHAR(50),               -- Which agent handled it
    intent_classified VARCHAR(50),
    data_accessed VARCHAR(MAX),           -- Which tables/stores were queried
    llm_calls INT DEFAULT 0,              -- Number of LLM API calls made
    total_tokens INT DEFAULT 0,
    response_time_ms INT,
    success BIT DEFAULT 1,
    error_message VARCHAR(MAX),
    ip_address VARCHAR(50)
);

CREATE INDEX IX_AuditLog_Timestamp ON AuditLog(timestamp);
CREATE INDEX IX_AuditLog_User ON AuditLog(user_id);
CREATE INDEX IX_AuditLog_Conversation ON AuditLog(conversation_id);
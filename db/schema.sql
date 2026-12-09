IF OBJECT_ID(N'dbo.users', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.users (
        id NVARCHAR(64) NOT NULL PRIMARY KEY,
        nombre NVARCHAR(200) NOT NULL,
        email NVARCHAR(255) NOT NULL UNIQUE,
        perfil NVARCHAR(30) NOT NULL CHECK (perfil IN (N'Administrador', N'Estándar')),
        estado NVARCHAR(20) NOT NULL CHECK (estado IN (N'Activo', N'Inactivo')),
        pass_hash NVARCHAR(255) NOT NULL,
        color NVARCHAR(30) NOT NULL DEFAULT N'dorado',
        created_at NVARCHAR(20) NOT NULL
    );
END;

IF OBJECT_ID(N'dbo.clients', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.clients (
        id NVARCHAR(64) NOT NULL PRIMARY KEY,
        nombre NVARCHAR(200) NOT NULL,
        tipo NVARCHAR(30) NOT NULL CHECK (tipo IN (N'Persona', N'Empresa')),
        tel NVARCHAR(50) NOT NULL,
        correo NVARCHAR(255) NOT NULL DEFAULT N'',
        dir NVARCHAR(300) NOT NULL DEFAULT N'',
        doc NVARCHAR(60) NOT NULL DEFAULT N'',
        estado NVARCHAR(30) NOT NULL CHECK (estado IN (N'Prospecto', N'Activo', N'En seguimiento', N'Inactivo')),
        resp NVARCHAR(64) NOT NULL,
        obs NVARCHAR(MAX) NOT NULL DEFAULT N'',
        fecha NVARCHAR(20) NOT NULL,
        prox NVARCHAR(20) NOT NULL DEFAULT N'',
        CONSTRAINT FK_clients_resp FOREIGN KEY (resp) REFERENCES dbo.users(id)
    );
END;

IF OBJECT_ID(N'dbo.inter', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.inter (
        id NVARCHAR(64) NOT NULL PRIMARY KEY,
        cid NVARCHAR(64) NOT NULL,
        tipo NVARCHAR(30) NOT NULL CHECK (tipo IN (N'Llamada', N'Reunión', N'Correo', N'Nota')),
        fecha NVARCHAR(30) NOT NULL,
        [desc] NVARCHAR(MAX) NOT NULL,
        res NVARCHAR(500) NOT NULL DEFAULT N'',
        uid NVARCHAR(64) NOT NULL,
        CONSTRAINT FK_inter_client FOREIGN KEY (cid) REFERENCES dbo.clients(id) ON DELETE CASCADE,
        CONSTRAINT FK_inter_user FOREIGN KEY (uid) REFERENCES dbo.users(id)
    );
END;

IF OBJECT_ID(N'dbo.resets', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.resets (
        id INT IDENTITY(1,1) NOT NULL PRIMARY KEY,
        email NVARCHAR(255) NOT NULL,
        code NVARCHAR(10) NOT NULL,
        exp BIGINT NOT NULL
    );
END;

IF OBJECT_ID(N'dbo.sessions', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.sessions (
        token NVARCHAR(128) NOT NULL PRIMARY KEY,
        uid NVARCHAR(64) NOT NULL,
        exp BIGINT NOT NULL,
        CONSTRAINT FK_sessions_user FOREIGN KEY (uid) REFERENCES dbo.users(id) ON DELETE CASCADE
    );
END;

IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = N'idx_clients_estado' AND object_id = OBJECT_ID(N'dbo.clients'))
    CREATE INDEX idx_clients_estado ON dbo.clients(estado);

IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = N'idx_clients_resp' AND object_id = OBJECT_ID(N'dbo.clients'))
    CREATE INDEX idx_clients_resp ON dbo.clients(resp);

IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = N'idx_clients_doc' AND object_id = OBJECT_ID(N'dbo.clients'))
    CREATE INDEX idx_clients_doc ON dbo.clients(doc);

IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = N'idx_inter_cid' AND object_id = OBJECT_ID(N'dbo.inter'))
    CREATE INDEX idx_inter_cid ON dbo.inter(cid);

IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = N'idx_inter_uid' AND object_id = OBJECT_ID(N'dbo.inter'))
    CREATE INDEX idx_inter_uid ON dbo.inter(uid);

IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = N'idx_inter_fecha' AND object_id = OBJECT_ID(N'dbo.inter'))
    CREATE INDEX idx_inter_fecha ON dbo.inter(fecha);

IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = N'idx_sessions_uid' AND object_id = OBJECT_ID(N'dbo.sessions'))
    CREATE INDEX idx_sessions_uid ON dbo.sessions(uid);

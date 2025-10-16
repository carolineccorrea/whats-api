# 🔐 ENDPOINTS DE AUTENTICAÇÃO - WPP API

## 📍 Base URL
```
http://localhost:8000
```

---

## 🆕 1. REGISTRAR NOVO USUÁRIO

**Endpoint:** `POST /api/auth/register`

**Descrição:** Cria um novo usuário no sistema com email único e senha criptografada.

### Request Body
```json
{
  "name": "Caroline Correa",
  "email": "carolinecorreadev@gmail.com",
  "password": "minhasenha123",
  "company_id": "kasoftware"
}
```

### Response (201 Created)
```json
{
  "_id": "67108a2b5c4d3e2f1a0b9c8d",
  "name": "Caroline Correa",
  "email": "carolinecorreadev@gmail.com",
  "company_id": "kasoftware",
  "is_active": true,
  "created_at": "2025-10-16T14:30:00Z",
  "updated_at": "2025-10-16T14:30:00Z"
}
```

### Exemplo cURL
```bash
curl --request POST \
  --url http://localhost:8000/api/auth/register \
  --header 'Content-Type: application/json' \
  --data '{
    "name": "Caroline Correa",
    "email": "carolinecorreadev@gmail.com",
    "password": "minhasenha123",
    "company_id": "kasoftware"
  }'
```

### Exemplo PowerShell
```powershell
$body = @{
    name = "Caroline Correa"
    email = "carolinecorreadev@gmail.com"
    password = "minhasenha123"
    company_id = "kasoftware"
} | ConvertTo-Json

Invoke-RestMethod -Uri "http://localhost:8000/api/auth/register" -Method POST -Body $body -ContentType "application/json"
```

### Validações
- ✅ Nome: 2-100 caracteres
- ✅ Email: formato válido e único
- ✅ Senha: mínimo 6 caracteres
- ✅ Company ID: opcional, máximo 100 caracteres

---

## 🔑 2. LOGIN DE USUÁRIO

**Endpoint:** `POST /api/auth/login`

**Descrição:** Autentica usuário e retorna token JWT.

### Request Body
```json
{
  "email": "carolinecorreadev@gmail.com",
  "password": "minhasenha123"
}
```

### Response (200 OK)
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiJjYXJvbGluZWNvcnJlYWRldkBnbWFpbC5jb20iLCJleHAiOjE3Mjk2MjcyMDB9.xyz123",
  "token_type": "bearer"
}
```

### Exemplo cURL
```bash
curl --request POST \
  --url http://localhost:8000/api/auth/login \
  --header 'Content-Type: application/json' \
  --data '{
    "email": "carolinecorreadev@gmail.com",
    "password": "minhasenha123"
  }'
```

### Exemplo PowerShell
```powershell
$body = @{
    email = "carolinecorreadev@gmail.com"
    password = "minhasenha123"
} | ConvertTo-Json

$response = Invoke-RestMethod -Uri "http://localhost:8000/api/auth/login" -Method POST -Body $body -ContentType "application/json"
$token = $response.access_token
Write-Host "Token: $token"
```

### Respostas de Erro
- `401 Unauthorized`: Email ou senha incorretos
- `401 Unauthorized`: Usuário inativo

---

## 👤 3. DADOS DO USUÁRIO ATUAL

**Endpoint:** `GET /api/auth/me`

**Descrição:** Retorna dados do usuário autenticado.

**Requer:** Token de autenticação

### Headers
```
Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
```

### Response (200 OK)
```json
{
  "_id": "67108a2b5c4d3e2f1a0b9c8d",
  "name": "Caroline Correa",
  "email": "carolinecorreadev@gmail.com",
  "company_id": "kasoftware",
  "is_active": true,
  "created_at": "2025-10-16T14:30:00Z",
  "updated_at": "2025-10-16T14:30:00Z"
}
```

### Exemplo cURL
```bash
curl --request GET \
  --url http://localhost:8000/api/auth/me \
  --header 'Authorization: Bearer SEU_TOKEN_AQUI'
```

### Exemplo PowerShell
```powershell
$headers = @{
    Authorization = "Bearer $token"
}

Invoke-RestMethod -Uri "http://localhost:8000/api/auth/me" -Method GET -Headers $headers
```

---

## 🔄 4. RENOVAR TOKEN

**Endpoint:** `POST /api/auth/refresh`

**Descrição:** Gera um novo token de acesso.

**Requer:** Token de autenticação válido

### Headers
```
Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
```

### Response (200 OK)
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.NEW_TOKEN",
  "token_type": "bearer"
}
```

### Exemplo cURL
```bash
curl --request POST \
  --url http://localhost:8000/api/auth/refresh \
  --header 'Authorization: Bearer SEU_TOKEN_AQUI'
```

### Exemplo PowerShell
```powershell
$headers = @{
    Authorization = "Bearer $token"
}

$newToken = Invoke-RestMethod -Uri "http://localhost:8000/api/auth/refresh" -Method POST -Headers $headers
Write-Host "Novo token: $($newToken.access_token)"
```

---

## 🚀 COMO USAR

### 1. Iniciar o Servidor

```bash
cd "C:/Users/Carol/Desktop/Projetos/backend/wpp-api"
venv\Scripts\python.exe -m uvicorn src.main:app --host 0.0.0.0 --port 8000 --reload
```

Ou usando Make:
```bash
make run
```

### 2. Fluxo Completo de Uso

#### a) Registrar Usuário
```powershell
$registro = @{
    name = "Caroline Correa"
    email = "carolinecorreadev@gmail.com"
    password = "minhasenha123"
    company_id = "kasoftware"
} | ConvertTo-Json

$user = Invoke-RestMethod -Uri "http://localhost:8000/api/auth/register" -Method POST -Body $registro -ContentType "application/json"
Write-Host "Usuário criado: $($user._id)"
```

#### b) Fazer Login
```powershell
$login = @{
    email = "carolinecorreadev@gmail.com"
    password = "minhasenha123"
} | ConvertTo-Json

$auth = Invoke-RestMethod -Uri "http://localhost:8000/api/auth/login" -Method POST -Body $login -ContentType "application/json"
$token = $auth.access_token
Write-Host "Token obtido: $token"
```

#### c) Acessar Dados do Usuário
```powershell
$headers = @{
    Authorization = "Bearer $token"
}

$userData = Invoke-RestMethod -Uri "http://localhost:8000/api/auth/me" -Method GET -Headers $headers
Write-Host "Dados do usuário: $($userData.name)"
```

---

## 📖 DOCUMENTAÇÃO INTERATIVA

Após iniciar o servidor, acesse:

- **Swagger UI:** http://localhost:8000/docs
- **ReDoc:** http://localhost:8000/redoc

Você pode testar todos os endpoints diretamente pelo navegador!

---

## ⚙️ CONFIGURAÇÕES

### Variáveis de Ambiente (.env)

```env
# MongoDB
MONGODB_URI="mongodb+srv://solid:frbWQWS3nsuba0J6@cluster1.5uscmda.mongodb.net/?retryWrites=true&w=majority&appName=Cluster1"
MONGODB_DATABASE=wpp_api

# JWT
JWT_SECRET_KEY=your-super-secret-jwt-key-change-this-in-production-min-32-chars
JWT_ALGORITHM=HS256
JWT_ACCESS_TOKEN_EXPIRE_MINUTES=1440
```

### Tempo de Expiração do Token

Por padrão, os tokens expiram em **24 horas** (1440 minutos). Você pode alterar isso na variável `JWT_ACCESS_TOKEN_EXPIRE_MINUTES`.

---

## 🔒 SEGURANÇA

- ✅ Senhas são **criptografadas com bcrypt**
- ✅ Tokens JWT assinados com **HS256**
- ✅ Validação de email único
- ✅ Proteção de rotas com middleware
- ✅ Conexão segura com MongoDB Atlas

---

## 🧪 TESTES

Executar testes de autenticação:

```bash
venv\Scripts\python.exe -m pytest tests/test_auth_logic_only.py -v
```

Resultado esperado: **12/12 testes passando** ✅

---

## 🛠️ TROUBLESHOOTING

### Erro 404 Not Found
- ✅ Verifique se o servidor está rodando
- ✅ Confirme a URL: `http://localhost:8000/api/auth/register`
- ✅ Verifique se o Content-Type é `application/json`

### Erro 401 Unauthorized
- ✅ Verifique se o token está no header Authorization
- ✅ Formato: `Bearer SEU_TOKEN_AQUI`
- ✅ Verifique se o token não expirou

### Erro 400 Bad Request
- ✅ Verifique o formato do JSON
- ✅ Valide os campos obrigatórios
- ✅ Confirme formato do email

---

## 📞 SUPORTE

- **Banco de Dados:** MongoDB Atlas ☁️
- **Status:** ✅ **FUNCIONANDO PERFEITAMENTE**
- **Servidor:** http://localhost:8000
- **Documentação:** http://localhost:8000/docs

**🎉 Sistema de autenticação completo e operacional!**

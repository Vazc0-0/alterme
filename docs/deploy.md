# Deploy do AlterMe (grátis)

Com isso, o AlterMe passa a funcionar no celular **fora de casa**, sem o PC ligado.

| Peça | Serviço | Custo |
|---|---|---|
| Banco | Neon (Postgres serverless) | Grátis |
| Backend | Azure Container Apps (desliga quando ninguém usa) | Grátis / créditos do Azure for Students |
| Imagem Docker | GitHub Container Registry (GHCR) | Grátis em repo público |
| App | APK gerado pelo EAS (Expo) | Grátis |

> Tempo estimado: ~40 minutos na primeira vez. Você só precisa fazer isso uma vez.

---

## 1. Banco de dados (Neon)

1. Crie uma conta em **neon.tech** (dá para entrar com o GitHub).
2. **Create project** → nome `alterme` → região mais perto (São Paulo, se aparecer).
3. Em **Connection string**, copie a URL. Ela começa com `postgresql://`.
4. Guarde: é o `DATABASE_URL`. As tabelas são criadas sozinhas no primeiro acesso.

## 2. Imagem Docker (GitHub)

1. Faça o push do projeto e crie uma tag:
   ```powershell
   git tag v1.0.0
   git push --tags
   ```
2. Na aba **Actions** do repositório, o workflow **Deploy** vai construir a imagem e publicar em
   `ghcr.io/vazc0-0/alterme-backend`.
3. Deixe a imagem pública: no seu perfil do GitHub → **Packages** → `alterme-backend` →
   **Package settings** → **Change visibility** → **Public**.

## 3. Backend (Azure Container Apps)

Instale o [Azure CLI](https://learn.microsoft.com/cli/azure/install-azure-cli) e, no PowerShell:

```powershell
az login
az extension add --name containerapp --upgrade
az provider register --namespace Microsoft.App
az provider register --namespace Microsoft.OperationalInsights

# Região: use uma permitida na sua assinatura de estudante (ex.: eastus, brazilsouth)
az group create --name alterme-rg --location eastus
az containerapp env create --name alterme-env --resource-group alterme-rg --location eastus
```

Prepare os segredos. O token do Google vai em base64 para não sofrer com aspas no terminal:

```powershell
cd C:\caminho\do\alterme\backend
$googleToken = [Convert]::ToBase64String([IO.File]::ReadAllBytes("token.json"))
$apiToken    = python -c "import secrets; print(secrets.token_urlsafe(32))"
$geminiKey   = "SUA-CHAVE-DO-GEMINI"
$databaseUrl = "URL-DA-NEON"
```

> Use um `API_TOKEN` **novo** na nuvem (não o mesmo do seu PC). Guarde-o: vai no app.

Crie o app:

```powershell
az containerapp create `
  --name alterme-api --resource-group alterme-rg --environment alterme-env `
  --image ghcr.io/vazc0-0/alterme-backend:latest `
  --target-port 8000 --ingress external `
  --min-replicas 0 --max-replicas 1 --cpu 0.25 --memory 0.5Gi `
  --secrets "api-token=$apiToken" "gemini-key=$geminiKey" "database-url=$databaseUrl" "google-token=$googleToken" `
  --env-vars "API_TOKEN=secretref:api-token" "GEMINI_API_KEY=secretref:gemini-key" "DATABASE_URL=secretref:database-url" "GOOGLE_TOKEN_JSON=secretref:google-token"
```

No fim, o comando mostra a URL (algo como `https://alterme-api.<algo>.eastus.azurecontainerapps.io`).
Teste no navegador: `https://SUA-URL/health` deve responder `{"status":"ok","versao":"1.0.0"}`.

> `--min-replicas 0`: o servidor **desliga quando ninguém usa** (por isso fica grátis).
> A primeira mensagem depois de um tempo parado demora ~10–20 s para "acordar". É normal.

### Atualizar depois de mudanças

Cada tag nova (`git tag v1.0.1 && git push --tags`) gera uma imagem nova. Para colocar no ar:

```powershell
az containerapp update --name alterme-api --resource-group alterme-rg `
  --image ghcr.io/vazc0-0/alterme-backend:latest
```

**Opcional — deploy automático:** se a sua conta permitir criar um *service principal*:

```powershell
$assinatura = az account show --query id -o tsv
az ad sp create-for-rbac --name alterme-deploy --role contributor `
  --scopes /subscriptions/$assinatura/resourceGroups/alterme-rg --json-auth
```

Copie o JSON inteiro para um segredo do repositório chamado `AZURE_CREDENTIALS`
(**Settings → Secrets and variables → Actions**). A partir daí, cada tag publica sozinha.
Contas de estudante às vezes bloqueiam isso; nesse caso, continue com o `az containerapp update`.

## 4. App no celular (APK)

1. Crie uma conta grátis em **expo.dev**.
2. Na pasta `app`:
   ```powershell
   npx eas-cli login
   npx eas-cli init          # liga o projeto à sua conta (uma vez)
   npx eas-cli build -p android --profile preview
   ```
3. Em ~15 minutos o EAS dá um link para baixar o `.apk`. Abra no celular e instale
   (o Android pede para permitir "instalar apps desconhecidos").
4. No app, em **Configurar**: URL `https://SUA-URL` e o `API_TOKEN` da nuvem.

## 5. Conferir

- `https://SUA-URL/health` → versão 1.0.0
- No app: mande "oi", depois "reunião amanhã às 10h" e aprove o card.
- Logs: `az containerapp logs show --name alterme-api --resource-group alterme-rg --follow`
- Métricas: `GET https://SUA-URL/v1/metricas` com o token.

## Segurança

- Todos os segredos ficam como **secrets** do Container App, nunca no código.
- Em produção (`AMBIENTE=prod`), `/docs` fica desligado e o CORS de desenvolvimento também.
- O `credentials.json` e o `token.json` nunca vão para o git (estão no `.gitignore`).
- Se um segredo vazar: gere outro e rode
  `az containerapp secret set --name alterme-api --resource-group alterme-rg --secrets "api-token=NOVO"`.

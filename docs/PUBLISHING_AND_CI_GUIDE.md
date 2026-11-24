# Guia Definitivo de Secrets, Deploy HTTPS e Publicação nas Lojas — VERBUM

Este guia lista exatamente **o que falta configurar externamente**, **onde colocar cada credencial** e **qual comando executar** para gerar os builds assinados `.aab` (Google Play), `.ipa` (Apple App Store) e subir o backend HTTPS em produção.

## 1. Backend em Produção (HTTPS Automático + SQLite + SMTP)
- **Serviço necessário:** Servidor Linux/VPS com Docker + domínio próprio (ex.: `app.verbumlectio.com.br` com registro DNS `A` apontando para o IP do servidor) + conta SMTP (ex.: Resend, Brevo, AWS SES ou Postmark).
- **Onde configurar:** no arquivo `.env` na raiz do servidor (criado a partir de `.env.example`).
- **Comandos:**
```bash
cp .env.example .env
python3 -c "import secrets; print(secrets.token_hex(32))"   # cole em VERBUM_SESSION_SECRET
# Preencha DOMAIN, VERBUM_CORS_ORIGIN e SMTP_HOST/SMTP_USER/SMTP_PASSWORD/SMTP_FROM no .env
docker compose up --build -d
# Verificar saúde HTTPS:
curl -s https://app.verbumlectio.com.br/api/health
# Agendar backup diário do SQLite (cron):
docker exec verbum-backend python3 scripts/backup_sqlite.py
```

## 2. Build Assinado Android (`.aab` — Google Play Store)
- **Conta necessária:** Google Play Console.
- **Credencial/arquivo a gerar localmente (uma única vez):**
```bash
keytool -genkey -v -keystore release-keystore.jks -keyalg RSA -keysize 2048 -validity 10000 -alias verbum-release
base64 -w 0 release-keystore.jks > keystore.b64
```
- **Onde configurar:** no repositório GitHub → **Settings → Secrets and variables → Actions → New repository secret**:
  - `ANDROID_KEYSTORE_BASE64` (conteúdo de `keystore.b64`)
  - `ANDROID_KEYSTORE_PASSWORD`
  - `ANDROID_KEY_ALIAS` (`verbum-release`)
  - `ANDROID_KEY_PASSWORD`

## 3. Build Assinado iOS (`.ipa` — Apple App Store)
- **Conta necessária:** Apple Developer Program (`https://developer.apple.com/`).
- **Arquivos/credenciais a exportar no Apple Developer Portal / Keychain Access (macOS):**
  1. Criar App ID `br.com.verbum.lectio`.
  2. Exportar o certificado **Apple Distribution** em formato `.p12` e converter: `base64 -i cert.p12 | pbcopy`.
  3. Baixar o **App Store Distribution Provisioning Profile** (`.mobileprovision`) e converter: `base64 -i verbum.mobileprovision | pbcopy`.
- **Onde configurar:** no repositório GitHub → **Settings → Secrets and variables → Actions**:
  - `APPLE_CERTIFICATE_BASE64`
  - `APPLE_CERTIFICATE_PASSWORD`
  - `APPLE_PROVISIONING_PROFILE_BASE64`
  - `APPLE_TEAM_ID` (ID de 10 caracteres da equipe Apple)
  - `CI_KEYCHAIN_PASSWORD` (qualquer senha forte aleatória para o keychain efêmero do runner)

## 4. Como Disparar os Builds e Baixar `.aab` e `.ipa`
1. Envie o repositório para a branch `main` no GitHub.
2. Abra **Actions → VERBUM — CI/CD Completo → Run workflow → `build_stores = true`**.
3. O pipeline executará automaticamente: testes Python/SQLite/Segurança → E2E Playwright mobile → Emulador Android API 35 + `app-release.aab` → iOS Simulator + `VERBUM.ipa` → `docker build`.
4. Baixe os artefatos `verbum-android-release-aab` e `verbum-ios-release-ipa` na aba **Artifacts** do workflow e envie via Google Play Console e Apple Transporter / App Store Connect.

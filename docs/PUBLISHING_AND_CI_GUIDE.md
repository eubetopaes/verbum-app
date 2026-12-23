# Guia Definitivo de Secrets, Build Assinado e Publicação nas Lojas — VERBUM

Este guia reúne **tudo o que precisa ser configurado externamente** para gerar os builds assinados `.aab` (Google Play Store, `targetSdk 36` / Android 16) e `.ipa` (Apple App Store) usando GitHub Actions.

---

## 1. Publicação na Google Play Store (Android `.aab`)

### 1.1 Criar conta no Google Play Console
1. Acesse https://play.google.com/console/signup com sua conta Google.
2. Escolha o tipo de conta:
   - **Pessoal:** taxa única de US$ 25. Contas pessoais novas exigem **Teste Fechado com pelo menos 12 testadores inscritos continuamente por 14 dias** antes de liberar Produção.
   - **Organização (CNPJ):** exige número D-U-N-S (gratuito), mas não exige os 14 dias de teste fechado.
3. Conclua a verificação de identidade (RG/CNH ou passaporte) e pagamento da taxa única.

### 1.2 Gerar a chave de assinatura (Keystore) no seu computador (uma única vez)
> **NUNCA** envie `release-keystore.jks` nem as senhas para o repositório Git (o repositório é público). Guarde uma cópia segura do arquivo `.jks` e das senhas em um gerenciador de senhas / backup criptografado.

```bash
keytool -genkey -v -keystore release-keystore.jks -keyalg RSA -keysize 2048 -validity 10000 -alias verbum-release
```

Converta para Base64:
- **Linux / macOS:**
  ```bash
  base64 -w 0 release-keystore.jks > keystore.b64    # Linux
  base64 -i release-keystore.jks -o keystore.b64     # macOS
  ```
- **Windows (PowerShell):**
  ```powershell
  [Convert]::ToBase64String([IO.File]::ReadAllBytes("release-keystore.jks")) | Out-File -Encoding ascii keystore.b64
  ```

### 1.3 Configurar os 4 Secrets no GitHub
Abra seu repositório no GitHub → **Settings → Secrets and variables → Actions → New repository secret** e cadastre:
- `ANDROID_KEYSTORE_BASE64` — conteúdo completo de `keystore.b64` (uma linha, sem espaços)
- `ANDROID_KEYSTORE_PASSWORD` — senha da keystore definida no `keytool`
- `ANDROID_KEY_ALIAS` — `verbum-release`
- `ANDROID_KEY_PASSWORD` — senha da chave definida no `keytool`

### 1.4 Gerar e baixar o `app-release.aab` pelo GitHub Actions
1. Abra no GitHub: **Actions → VERBUM — CI/CD Completo → Run workflow**.
2. Em **`build_stores`**, mantenha **`android`** (não exige secrets da Apple).
3. Ajuste `version_code` (ex.: `1`, `2`, `3`...) e `version_name` (ex.: `1.0.0`).
4. Ao concluir, baixe o artefato **`verbum-android-release-aab`** na aba **Artifacts** do workflow (dentro do zip está o arquivo `app-release.aab` assinado, pronto para upload).

### 1.5 Criar o app e subir no Google Play Console
1. Clique em **Criar app** → Nome: `VERBUM — Oração & Bíblia`, Idioma padrão: `Português (Brasil)`, Gratuito.
2. Envie as artes prontas da pasta `store-assets/`:
   - **Ícone do app (512×512):** `store-assets/icons/play-store-icon-512.png`
   - **Gráfico de recursos (1024×500):** `store-assets/play-store/feature-graphic-1024x500.png`
   - **Capturas de tela de celular (1080×1920):** `store-assets/play-store/01-*.png` até `05-*.png`
3. Use os textos e respostas prontas de `store-assets/STORE_METADATA.md` para:
   - Política de Privacidade: `https://verbum-app-frontend.vercel.app/privacy.html`
   - Segurança de dados, Acesso ao app, Anúncios e Classificação indicativa.
4. Em **Testes → Teste fechado**, crie uma versão, suba o `app-release.aab`, adicione a lista de e-mails dos seus amigos (recomenda-se 16 a 20 amigos para garantir folga acima dos 12 exigidos) e envie para revisão.
5. Assim que o Teste Fechado for aprovado, envie o link de participação aos amigos — eles já instalam o VERBUM pela Play Store e, após 14 dias contínuos com 12+ testadores, o botão **Solicitar acesso à produção** é liberado.

---

## 2. Build Assinado iOS (`.ipa` — Apple App Store)
- **Conta necessária:** Apple Developer Program (`https://developer.apple.com/`).
- **Arquivos/credenciais a exportar no Apple Developer Portal / Keychain Access (macOS):**
  1. Criar App ID `br.com.verbum.lectio`.
  2. Exportar o certificado **Apple Distribution** em formato `.p12` e converter: `base64 -i cert.p12 | pbcopy`.
  3. Baixar o **App Store Distribution Provisioning Profile** (`.mobileprovision`) e converter: `base64 -i verbum.mobileprovision | pbcopy`.
- **Secrets no GitHub Actions:** `APPLE_CERTIFICATE_BASE64`, `APPLE_CERTIFICATE_PASSWORD`, `APPLE_PROVISIONING_PROFILE_BASE64`, `APPLE_TEAM_ID`, `CI_KEYCHAIN_PASSWORD`.
- Para compilar Android + iOS juntos, rode o workflow com **`build_stores = all`**.

---

## 3. Backend Opcional (HTTPS + SQLite + SMTP)
A versão atual publicada na Vercel e no app Android funciona 100% sem backend próprio (sem conta, dados locais no aparelho). Caso deseje ativar contas e sincronização no futuro, use `.env.example` e `docker compose up --build -d` em um servidor Linux com Docker e domínio próprio.

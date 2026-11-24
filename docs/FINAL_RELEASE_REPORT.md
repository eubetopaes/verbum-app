# Relatório Final de Entrega e Estado Real de Publicação — VERBUM (Fase 7)

**Data:** 23 de Novembro de 2026  
**Versão:** `1.0.0` (Build `1`) | **ID:** `br.com.verbum.lectio`

## 1. Funcionalidades Implementadas e Verificadas
- **Evangelho & Liturgia Diária (365/366 dias):** auto-alimentado via `liturgia.up.railway.app/v2/` com seletor de qualquer data, atalhos de solenidades, 1ª Leitura, Salmo, 2ª Leitura, Oração Coleta, áudio (`speechSynthesis`), grifo de versículos e cache local.
- **Obra Sacra Diária Não Repetitiva:** pintura sacra em domínio público via Wikimedia Commons indexada por dia do ano com registro anti-repetição + prancha sacra procedural `<canvas>` única por data como renderização imediata/offline.
- **Evangelho Explicado & Homilia Explicada:** estudo versículo por versículo, glossário bíblico contextual, tese central, 3 pilares expansíveis e checklist de propósito diário.
- **Lectio Divina Guiada:** 4 etapas (`Lectio`, `Meditatio`, `Oratio`, `Contemplatio`), diário espiritual persistente e temporizador de silêncio com sino harmônico Web Audio API.
- **Bíblia Católica Completa (73 livros):** 46 do Antigo Testamento (incluindo os 7 deuterocanônicos) + 27 do Novo Testamento, busca sem acentos por nome/sigla e leitor de capítulos via `cdn.jsdelivr.net/gh/Dancrf/biblia-db@main/`.
- **Backend Real & Segurança (`backend/`):** API REST Python 3.11 + SQLite (`WAL` + `FOREIGN KEYS`), autenticação completa (`register`, `login`, `logout`, `forgot-password`, `reset-password`, `DELETE /api/auth/account`), hash `scrypt` com sal único por usuário, tokens assinados HMAC-SHA256 com revogação em banco, validação de entradas, rate limiting, cabeçalhos de segurança, backup online SQLite, exportação LGPD e container Docker.

## 2. Testes Reais Executados (`python3 tests/run_all_tests.py`)
- **Total executado:** 8 suítes reais em `5.654s` — **8 aprovadas, 0 falhas**.
  - Unitários: `scrypt` + unicidade de sal, integridade/adulteração de token HMAC, validadores de e-mail/senha/nome/data.
  - Integração & Persistência: primeiro acesso (PWA, privacidade, termos, health), cadastro, bloqueio de e-mail duplicado (`409`), sincronização de grifos/diário/propósitos/preferências, **reinicialização real do servidor mantendo dados no SQLite**, exportação LGPD, backup online SQLite e revogação de sessão no logout (`401`).
  - Recuperação de senha & Exclusão de conta: solicitação e consumo de código de 6 dígitos, invalidação da senha antiga, exclusão definitiva com confirmação de senha (`403` com senha incorreta, `200` com senha correta).
  - Segurança: JSON malformado (`400`), acesso não autenticado (`401`), tentativa de SQL Injection bloqueada, Path Traversal bloqueado, Rate Limiter acionando `429`.
  - Desempenho & APIs externas: 40 requisições em `/api/health` com média `1.27ms` e `P95 = 1.81ms`; conectividade verificada na API de Liturgia Diária e no catálogo de 73 livros da Bíblia Católica.
  - Validação estática do frontend: `check_web_app.py` com `0 error(s)`.

## 3. Problemas Ainda Existentes / Restrições Reais do Ambiente
- **Binários nativos assinados (`.aab` Android e `.ipa` iOS) não foram gerados dentro deste container Linux** porque o ambiente não possui Android SDK/Gradle nem macOS/Xcode, nem certificados reais de assinatura do desenvolvedor (Apple Developer Program / Google Play Upload Keystore).
- **Envio real de e-mail na recuperação de senha:** o fluxo de código com validade de 15 minutos e uso único está operacional no backend, mas o disparo SMTP real requer preenchimento das credenciais `SMTP_*` em `backend/.env`.
- **Testes em dispositivos físicos / emuladores iOS e Android:** não executados neste servidor Linux sem emulador; devem ser rodados no Xcode Simulator e Android Emulator após `npx cap sync`.

## 4. Credenciais e Configurações Externas Necessárias para Publicação
1. **Servidor de Produção (Docker/Cloud):** definir `VERBUM_SESSION_SECRET` (64 hex aleatórios), domínio HTTPS (`VERBUM_CORS_ORIGIN`) e credenciais `SMTP_*` em `backend/.env`.
2. **Google Play Store:** conta Google Play Console, arquivo Keystore (`.jks`) e variáveis `ANDROID_KEYSTORE_BASE64`, `ANDROID_KEYSTORE_PASSWORD`, `ANDROID_KEY_ALIAS`, `ANDROID_KEY_PASSWORD` nos Secrets do GitHub Actions (`.github/workflows/ci-cd.yml`) para gerar `app-release.aab` com `targetSdk 35`.
3. **Apple App Store:** conta Apple Developer Program, Apple Distribution Certificate, Provisioning Profile e Mac/macOS runner (Xcode 16+) para arquivar e enviar o `.ipa` via App Store Connect.

## 5. Instruções Rápidas de Execução Local e Publicação
```bash
# 1. Rodar testes automatizados
python3 tests/run_all_tests.py

# 2. Subir backend + frontend PWA localmente (http://localhost:8080)
cp backend/.env.example backend/.env
python3 backend/server.py
# ou com Docker:
docker compose up --build -d

# 3. Gerar projetos nativos Android e iOS com Capacitor
npm install
npx cap add android && npx cap add ios
npx cap sync
```

# Relatório de Auditoria Técnica — VERBUM (Fase 1)

**Data da Auditoria:** 23 de Novembro de 2026  
**Projeto Base:** `verbum_lectio.html` (Aplicativo Web Interativo de Lectio Divina, Liturgia Diária e Bíblia Católica)

## 1. Inventário do Projeto Existente
- **Tecnologia atual:** Single-File HTML5/CSS3/Vanilla JavaScript (`3.639` linhas), tipografia editorial (`Cormorant Garamond`, `Lora`, `Inter`), ícones Lucide (`0.460.0`), renderização `<canvas>` procedural para pranchas sacras.
- **Telas e Funcionalidades já operacionais (preservadas integralmente):**
  1. **Evangelho do Dia:** Auto-alimentado para todos os dias do ano via `https://liturgia.up.railway.app/v2/`, seletor de data, atalhos de solenidades, destaque tátil de versículos, áudio (`speechSynthesis`), leitura complementar (1ª Leitura, Salmo, 2ª Leitura, Coleta) e obra sacra diária não repetitiva via Wikimedia Commons + `<canvas>` procedural.
  2. **Evangelho Explicado:** Estudo versículo por versículo com contexto histórico-litúrgico, chave teológica, aplicação prática e glossário bíblico contextual.
  3. **Homilia Explicada:** Tese central, 3 pilares expansíveis, exame de consciência / propósitos interativos e oração final.
  4. **Lectio Divina:** Fluxo monástico em 4 etapas (`Lectio`, `Meditatio`, `Oratio`, `Contemplatio`) com diário espiritual, temporizador de silêncio e sino harmônico Web Audio API.
  5. **Bíblia Católica Completa:** 73 livros (46 Antigo Testamento com os 7 deuterocanônicos + 27 Novo Testamento), busca sem acentos por nome/sigla e leitor de capítulos via `cdn.jsdelivr.net/gh/Dancrf/biblia-db@main/`.

## 2. Lacunas Identificadas para Publicação Comercial
| Área | Situação Anterior | Ação Necessária |
| --- | --- | --- |
| Backend & Banco de Dados | Inexistente (apenas `localStorage` local) | Implementar API REST real com banco relacional SQLite (WAL + Foreign Keys) e persistência multi-dispositivo |
| Autenticação & Sessão | Inexistente | Implementar cadastro, login, logout, recuperação/redefinição de senha e exclusão definitiva de conta (exigência Apple App Store Guideline 5.1.1(v)) |
| Segurança & Privacidade | Sem políticas legais, sem validação de servidor, sem rate limiting | Implementar `scrypt` com sal criptográfico, tokens HMAC-SHA256 com revogação em banco, rate limiting, cabeçalhos de segurança, Política de Privacidade (LGPD) e Termos de Uso |
| Offline & Mobile Nativo | Sem `manifest.webmanifest`, Service Worker ou projeto Capacitor | Adicionar PWA completa + configuração Capacitor 6 para Android (targetSdk 35) e iOS (Bundle ID, Info.plist, PrivacyInfo.xcprivacy) |
| Testes Automatizados | Apenas checagem estática HTML | Implementar e executar suíte real de testes (unitários, integração, auth, persistência, validação, segurança, API e desempenho) |
| Build de Lojas (`.aab`/`.ipa`) | Não configurado | Gerar ícones 1024×1024 (sem alfa), splash screens, metadados, workflow CI/CD e documentar restrição de ambiente (container Linux sem Android SDK nem macOS/Xcode) |

## 3. Auditoria do Ambiente de Execução
- **Sistema Operacional:** Linux x86_64 (Debian 12)
- **Runtimes disponíveis:** Python `3.11.2` (`sqlite3` e `Pillow` nativos), Node.js `v18.20.4`, npm `9.2.0`, OpenJDK `17.0.21`.
- **Restrições reais verificadas:** Não há Android SDK/Gradle nem macOS/Xcode instalados neste servidor Linux. Portanto, a geração final dos binários assinados `.aab` e `.ipa` deve ser executada no pipeline CI/CD fornecido (`.github/workflows/ci-cd.yml`) ou em máquina local com Android Studio / Xcode e chaves reais do desenvolvedor.

# Metadados Oficiais para Lojas — VERBUM

- **Nome do app (Google Play — máx. 30 caracteres):** `VERBUM — Oração & Bíblia` *(24 caracteres)*
- **Nome curto no aparelho:** `VERBUM`
- **Package Name / Application ID:** `br.com.verbum.lectio`
- **Versão / Build inicial:** `1.0.0` (`versionCode: 1`)
- **Target SDK / Compile SDK (Android):** `36` (Android 16) · **Min SDK:** `24` (Android 7.0)
- **Categoria (Google Play):** Livros e referências *(ou Estilo de vida)*
- **Tags sugeridas:** Religião, Bíblia, Oração, Leitura, Espiritualidade
- **Gratuito / Pago:** Gratuito, sem anúncios e sem compras no app
- **Classificação Etária:** Livre (L) / IARC 3+
- **E-mail de contato do desenvolvedor:** `betopaesidwt@gmail.com`
- **Site oficial:** `https://verbum-app-frontend.vercel.app`
- **URL de Política de Privacidade:** `https://verbum-app-frontend.vercel.app/privacy.html`
- **URL de Termos de Uso:** `https://verbum-app-frontend.vercel.app/terms.html`

---

## Descrição Curta (Google Play — máx. 80 caracteres)
Evangelho do dia, Lectio Divina, Terço guiado e Bíblia Católica (73 livros).

*(76 caracteres)*

## Descrição Completa (Google Play — máx. 4000 caracteres)
O VERBUM reúne, em uma experiência silenciosa e contemplativa, tudo o que você precisa para sua oração diária católica em português brasileiro — gratuito, sem anúncios e sem necessidade de criar conta:

• **Evangelho e Liturgia Diária:** 1ª Leitura, Salmo, 2ª Leitura (quando houver), Aclamação e Evangelho de todos os dias do ano, com cor litúrgica, santo/celebração do dia e arte sacra contemplativa.
• **Ouvir o Evangelho:** leitura em voz alta versículo a versículo para acompanhar em silêncio ou em deslocamento.
• **Evangelho e Homilia Explicados:** contexto histórico-litúrgico, pontos de meditação, exame de consciência e propósito diário.
• **Lectio Divina Guiada:** caminho em quatro etapas tradicionais (Lectio, Meditatio, Oratio e Contemplatio) com anotações pessoais e temporizador de silêncio com sino suave.
• **Terço Guiado Conta a Conta:** mistérios do dia, orações essenciais, exame de consciência e estrutura da Liturgia das Horas.
• **Novena de Natal:** preparação com as Antífonas do Ó (16 a 24 de dezembro).
• **Bíblia Católica Completa (73 livros):** 46 livros do Antigo Testamento (incluindo os deuterocanônicos) e 27 do Novo Testamento, com busca rápida por livro, referência e texto.
• **Funciona Offline & Privacidade Local:** cache da liturgia para até 7 dias sem internet, exportação/importação manual dos seus dados locais e opção para apagar tudo no próprio aparelho.
• **Compartilhar nos Stories:** gere uma arte contemplativa do Evangelho do dia para compartilhar com amigos e comunidade.

---

## Subtítulo (App Store — máx. 30 caracteres)
Liturgia Diária e Lectio Divina

## Palavras-chave (App Store)
lectio divina,evangelho do dia,liturgia diaria,biblia catolica,terco,homilia,oracao,catolico,salmos

---

## Respostas prontas para formulários do Google Play Console

### 1. Acesso ao app (App Access)
- **Todas as funcionalidades estão disponíveis sem acesso especial?** → **Sim** (não existe tela de login nem conta nesta versão).

### 2. Anúncios (Ads)
- **Seu app contém anúncios?** → **Não**.

### 3. Segurança de dados (Data Safety)
- **Seu app coleta ou compartilha algum dos tipos de dados do usuário obrigatórios?** → **Não**.
  - Justificativa real alinhada a `frontend/privacy.html`: nesta versão não há criação de conta, login, analytics, SDK de publicidade nem envio das anotações do usuário para servidores do VERBUM. Grifos, anotações da Lectio Divina, propósitos, exame de consciência e progressos ficam armazenados exclusivamente no armazenamento local do dispositivo (`localStorage` / cache offline), e podem ser exportados ou apagados pelo próprio usuário no rodapé do app.
  - As requisições externas são apenas consultas de leitura de conteúdo público (liturgia, Bíblia, calendário litúrgico, arte sacra no Wikimedia Commons e fontes).

### 4. Público-alvo e conteúdo
- **Faixa etária:** Todas as idades / 13+ e adultos (não é um app voltado especificamente para crianças — responder **Não** para "App criado principalmente para crianças" evita exigências do programa *Para a família*).
- **Classificação indicativa (IARC):** Responder **Não** para violência, sexo, linguagem imprópria, substâncias controladas, jogos de azar e interação/chat entre usuários → resultado esperado: **Livre (L)**.

### 5. Notas para Revisão (Google Play / App Store)
- Não há login nem conta nesta versão; todas as abas funcionam imediatamente no primeiro acesso.
- Todos os dados pessoais de oração (grifos, anotações, progresso do Terço e preferências) permanecem apenas localmente no dispositivo.
- Não há anúncios, rastreamento publicitário nem compras no aplicativo.

---

## Checklist de Artes da Ficha da Loja (`store-assets/`)
- **Ícone do app (512×512 PNG):** `store-assets/icons/play-store-icon-512.png`
- **Gráfico de recursos (1024×500 PNG):** `store-assets/play-store/feature-graphic-1024x500.png`
- **Capturas de tela de celular (1080×1920 PNG):** `store-assets/play-store/screenshot-*.png`

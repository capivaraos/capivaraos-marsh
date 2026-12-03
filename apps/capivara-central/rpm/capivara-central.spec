Name:           capivara-central
Version:        0.3.0
Release:        3%{?dist}.marsh
Summary:        COS Dev Center — CapivaraOS Marsh onboarding

# The app is GPLv3; the "COS Dev" icon is a reserved trademark.
License:        GPL-3.0-or-later AND LicenseRef-CapivaraOS-Trademark
URL:            https://capivaraos.org
Source0:        %{name}-%{version}.tar.gz
BuildArch:      noarch
BuildRequires:  gettext
BuildRequires:  python3

# QML/Kirigami interface with a PySide6 backend; privileged installs use polkit.
Requires:       python3-pyside6
Requires:       kf6-kirigami
Requires:       kf6-qqc2-desktop-style
Requires:       polkit
Requires:       flatpak
# curl: used by the mise installer ("Language tracks" card).
Requires:       curl
# git: global hook template of the "GitHub CLI + pre-commit" card.
Requires:       git
# pciutils: lspci, used by the GPU card to find the graphics card.
Requires:       pciutils
# podman: Open WebUI runs in a rootless container ("Dev tools" card).
Requires:       podman
# konsole: terminal for the interactive gh login (gh auth login).
Requires:       konsole

%description
COS Dev Center is the onboarding app of CapivaraOS Marsh. At the first login it
offers one-click installation of the optional extras of the development
workstation, such as local AI (Ollama, Alpaca and the Continue extension in
VSCodium). Native KDE Plasma interface (Kirigami); the steps that need an
administrator are authenticated by polkit.

%prep
%autosetup -n %{name}-%{version}

%build
for po in po/*.po; do
    lang=$(basename "$po" .po)
    mkdir -p "locale/$lang/LC_MESSAGES"
    msgfmt --check -o "locale/$lang/LC_MESSAGES/%{name}.mo" "$po"
done

%check
python3 tests/check-i18n.py

%install
# --- Application code (Python + QML) ---
install -d %{buildroot}%{_datadir}/%{name}
install -m0644 capivara-central.py %{buildroot}%{_datadir}/%{name}/capivara-central.py
install -m0644 backend.py          %{buildroot}%{_datadir}/%{name}/backend.py
install -m0644 i18n.py             %{buildroot}%{_datadir}/%{name}/i18n.py
cp -a qml %{buildroot}%{_datadir}/%{name}/qml

# --- Translations ---
install -d %{buildroot}%{_datadir}/locale
cp -a locale/. %{buildroot}%{_datadir}/locale/
%find_lang %{name}

# --- Launcher in /usr/bin ---
install -Dm0755 capivara-central %{buildroot}%{_bindir}/capivara-central

# --- Helpers in /usr/libexec ---
install -Dm0755 libexec/setup-ai                %{buildroot}%{_libexecdir}/%{name}/setup-ai
install -Dm0755 libexec/install-ai-system       %{buildroot}%{_libexecdir}/%{name}/install-ai-system
install -Dm0755 libexec/setup-langs             %{buildroot}%{_libexecdir}/%{name}/setup-langs
install -Dm0755 libexec/setup-gpu               %{buildroot}%{_libexecdir}/%{name}/setup-gpu
install -Dm0755 libexec/install-gpu-system      %{buildroot}%{_libexecdir}/%{name}/install-gpu-system
install -Dm0755 libexec/setup-devtools          %{buildroot}%{_libexecdir}/%{name}/setup-devtools
install -Dm0755 libexec/install-devtools-system %{buildroot}%{_libexecdir}/%{name}/install-devtools-system
install -Dm0755 libexec/setup-gh                %{buildroot}%{_libexecdir}/%{name}/setup-gh
install -Dm0755 libexec/install-gh-system       %{buildroot}%{_libexecdir}/%{name}/install-gh-system
install -Dm0755 libexec/setup-upgrade           %{buildroot}%{_libexecdir}/%{name}/setup-upgrade
install -Dm0755 libexec/upgrade-system          %{buildroot}%{_libexecdir}/%{name}/upgrade-system

# --- polkit action ---
install -Dm0644 data/org.capivaraos.central.policy \
    %{buildroot}%{_datadir}/polkit-1/actions/org.capivaraos.central.policy

# --- .desktop and icon ---
install -Dm0644 data/org.capivaraos.Central.desktop \
    %{buildroot}%{_datadir}/applications/org.capivaraos.Central.desktop
for S in 48 64 128 256 512; do
    install -Dm0644 data/org.capivaraos.Central-${S}.png \
        %{buildroot}%{_datadir}/icons/hicolor/${S}x${S}/apps/org.capivaraos.Central.png
done

# --- First-boot autostart (through /etc/skel; opens once, at the first login) ---
install -Dm0644 data/org.capivaraos.Central-autostart.desktop \
    %{buildroot}%{_sysconfdir}/skel/.config/autostart/org.capivaraos.Central.desktop

%files -f %{name}.lang
%license LICENSE
%doc README.md
%{_datadir}/%{name}/
%{_bindir}/capivara-central
%{_libexecdir}/%{name}/
%{_datadir}/polkit-1/actions/org.capivaraos.central.policy
%{_datadir}/applications/org.capivaraos.Central.desktop
%{_datadir}/icons/hicolor/*/apps/org.capivaraos.Central.png
%{_sysconfdir}/skel/.config/autostart/org.capivaraos.Central.desktop

%changelog
* Tue Dec 01 2026 CapivaraOS Bot <capivaraos-bot@users.noreply.github.com> - 0.3.0-3.marsh
- The GPU card checks the signature of the RPM Fusion release packages and
  stops if they cannot be verified, downloaded or installed.
- The GPU card identifies NVIDIA and AMD graphics cards by their PCI vendor
  ID. Other graphics cards no longer get the AMD packages.

* Tue Dec 01 2026 CapivaraOS Bot <capivaraos-bot@users.noreply.github.com> - 0.3.0-2.marsh
- Installation steps are in English, with a Brazilian Portuguese translation,
  and follow the session language. Password prompts follow the system locale.
  Output of other tools is not translated; capivaraos-upgrade prints in
  Portuguese.
- Comments written to .bashrc and to the sample pre-commit file are in English.

* Tue Dec 01 2026 CapivaraOS Bot <capivaraos-bot@users.noreply.github.com> - 0.3.0-1.marsh
- The app window and menu entry are in English, with a Brazilian Portuguese
  translation, and follow the session language. Installation steps and
  password prompts are in Portuguese.
- Progress lines are no longer split in the middle of a line.

* Mon Sep 28 2026 CapivaraOS Bot <capivaraos-bot@users.noreply.github.com> - 0.2.0-4.marsh
- COS Dev no F45 (PROD-113), espelha o resto da decisão do ROCm do Snout:
  (1) card "Ligar GPU" refocado em NVIDIA ("Ligar GPU (NVIDIA)") — em AMD a
  aceleração (ROCm) já vem junto da IA local no F45; (2) guard de lock do dnf:
  Backend._dnf_busy() (pgrep) + guard_dnf nas 5 ações que usam dnf (ai/gpu/
  devtools/gh/upgrade-download) — falha rápido com aviso em vez de travar em
  "Waiting for a lock" enquanto a IA local (pesada por causa do ROCm) roda.

* Mon Sep 28 2026 CapivaraOS Bot <capivaraos-bot@users.noreply.github.com> - 0.2.0-3.marsh
- IA local no Fedora 45: aviso do ROCm (PROD-113). O `ollama` do Fedora 45 passou a
  exigir `ollama-rocm` (dep dura) -> `dnf install ollama` baixa vários GB de ROCm
  mesmo em CPU. O card "IA local" agora avisa ("baixa vários GB — inclui o suporte
  a GPU AMD/ROCm no F45") e o passo do install-ai-system reflete isso. Decisão do
  comunidade: aceitar (sem bloquear).

* Mon Sep 21 2026 CapivaraOS Bot <capivaraos-bot@users.noreply.github.com> - 0.2.0-2.marsh
- Icone do COS Dev regenerado do master transparente (brand-assets/cos-dev-icon.png):
  a tile branca "cos dev by CapivaraOS" com fundo alpha e cantos limpos (sem os
  "quadradinhos" de xadrez). 5 tamanhos (48/64/128/256/512) em PNG RGBA. Asset comum
  as 3 spins, propagado do Pup 2.x.
- Docker no F45 (install-devtools-system): o repo do Docker demora a publicar o
  diretorio de um Fedora recem-lancado (/linux/fedora/45/ = 404 no Beta) e o Fedora
  nao empacota docker-ce -> "Ferramentas de dev" falhava. install_docker agora acha
  a versao de Fedora mais recente ja publicada pelo Docker (F-anterior serve) e fixa
  o baseurl nela; se nenhuma responder, avisa e segue sem derrubar o card (o usuario
  tem podman). Portado do Pup. Revisar no GA do F45.

* Thu Sep 10 2026 CapivaraOS Bot <capivaraos-bot@users.noreply.github.com> - 0.2.0-1.marsh
- Card "Atualizar o CapivaraOS" (FEAT-116): o "botao de atualizar" no modelo do
  Fedora ("nova versao disponivel"). So aparece quando ha versao nova (sonda
  assincrona backend.checkUpgrade via `capivaraos-upgrade check`, read-only).
  Fluxo em dois passos: "Baixar atualizacao" (privilegiado, com snapshot snapper
  antes) e, apos o download, "Reiniciar e aplicar" (dialogo de confirmacao ->
  transacao offline no reboot). Reusa a engine capivaraos-upgrade (FEAT-115) via
  helpers setup-upgrade (usuario) -> upgrade-system (root, pkexec) e a polkit
  action org.capivaraos.central.system-upgrade.
- SEM dependencia RPM rigida de capivaraos-upgrade/capivaraos-repos: o card
  detecta a ferramenta em runtime (which) e fica escondido se ausente -- assim a
  ISO nao puxa o repo de updates antes de ele estar no ar (guardrail FEAT-111).

* Thu Aug 27 2026 CapivaraOS Bot <capivaraos-bot@users.noreply.github.com> - 0.1.8-1.marsh
- Faixa "Instalados" no topo do catalogo: mini-lancador com o que ja foi
  instalado pelo Dev Center — botao Abrir p/ Alpaca, VS Code, Open WebUI
  (navegador em :3000) e gh; Docker e as trilhas aparecem como chip.
  backend.installedApps()/openApp().
- Cards de selecao multipla agora mostram o que ja esta instalado: Trilhas
  ("Instalado: Python, Go" via mise) e Ferramentas de dev (VS Code/Cline/
  Open WebUI/Docker). Novo ActionCard.statusText; refreshState() reavalia tudo
  ao fim de cada instalacao (inclusive em falha parcial).

* Thu Aug 27 2026 CapivaraOS Bot <capivaraos-bot@users.noreply.github.com> - 0.1.7-1.marsh
- Ferramentas de dev (FEAT-120): o Open WebUI agora e best-effort — se o
  download da imagem (varios GB) falhar por rede ou falta de espaco, vira AVISO
  e NAO derruba mais o card inteiro (VS Code/Docker/Cline seguem valendo).
  Separa 'podman pull' do 'run' e da uma dica clara (rede/espaco em disco).

* Thu Aug 27 2026 CapivaraOS Bot <capivaraos-bot@users.noreply.github.com> - 0.1.6-1.marsh
- Fecha os cards restantes do catalogo (FEAT-90):
  * "Ligar GPU" (FEAT-119): detecta AMD/NVIDIA e instala ROCm ou driver+CUDA
    (RPM Fusion) via polkit; reinicia o ollama p/ usar a GPU. Sem GPU: usa CPU.
  * "Ferramentas de dev" (FEAT-120): folha de selecao — VS Code (repo MS) e
    Docker CE (repo Docker) via polkit; Cline (extensao code/codium) e
    Open WebUI (container rootless podman) por usuario.
  * "GitHub CLI + pre-commit" (FEAT-121): instala gh + pre-commit (Fedora),
    configura template global de hooks + config de exemplo (gitleaks/ShellCheck/
    chaves); botao "Entrar no GitHub" abre gh auth login num terminal.
- Novas polkit actions: enable-gpu, install-devtools, install-gh.
- Requires: git, podman, konsole.

* Wed Aug 26 2026 CapivaraOS Bot <capivaraos-bot@users.noreply.github.com> - 0.1.5-1.marsh
- Correcao critica: o launcher passa a usar /usr/bin/python3 (interpretador do
  SISTEMA), nao o "python3" do PATH. Depois de instalar a trilha de Python (mise),
  o "python3" do usuario apontava para um Python SEM PySide6 e o app fechava no
  import (ModuleNotFoundError: No module named 'PySide6'). Afeta qualquer toolchain
  de Python do usuario (mise/pyenv/venv/conda). BUG do COS Dev Center.

* Wed Aug 26 2026 CapivaraOS Bot <capivaraos-bot@users.noreply.github.com> - 0.1.4-1.marsh
- Card "Trilhas de linguagem" (FEAT-118): substitui o stub "Em breve". Folha de
  selecao (Node/Python/Go/Rust/Java) que instala via mise por USUARIO (sem root):
  helper setup-langs instala o mise em ~/.local, ativa no bash e roda
  "mise use --global <lang>@latest". Requires: curl (instalador do mise).

* Wed Aug 26 2026 CapivaraOS Bot <capivaraos-bot@users.noreply.github.com> - 0.1.3-1.marsh
- Card "IA local": botao "Abrir o Alpaca" quando instalado (abre direto, sem
  cacar no menu). openAiLocal() no backend (flatpak run com.jeffser.Alpaca).
- Deteccao de instalado agora exige Ollama E Alpaca (antes marcava "Instalado"
  so pelo Ollama, mesmo se o Alpaca falhasse) -- se faltar Alpaca, o card volta
  a oferecer instalar.
- Helper: garante o remote Flathub (--if-not-exists) antes de instalar o Alpaca.

* Tue Aug 25 2026 CapivaraOS Bot <capivaraos-bot@users.noreply.github.com> - 0.1.2-1.marsh
- Icone "COS Dev": recorte por mascara de retangulo arredondado -> os 4 cantos
  ficam limpos por igual (a sombra deixava resto cinza nos cantos de baixo).

* Tue Aug 25 2026 CapivaraOS Bot <capivaraos-bot@users.noreply.github.com> - 0.1.1-1.marsh
- Renomeia o app para "COS Dev Center" (nome exibido; id tecnico segue
  org.capivaraos.Central / capivara-central).
- Novo icone "COS Dev" (tile arredondado com fundo transparente), instalado em
  varios tamanhos nativos (48/64/128/256/512) no hicolor.

* Mon Aug 24 2026 CapivaraOS Bot <capivaraos-bot@users.noreply.github.com> - 0.1.0-1.marsh
- MVP: casca do onboarding (Kirigami) + card "IA local" (Ollama + Alpaca +
  extensao Continue), com etapa privilegiada via polkit. FEAT-90.

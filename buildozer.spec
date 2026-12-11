[app]

# Nome exibido no ícone do app no celular
title = Residência Questões

# Nome interno do pacote (apenas letras minúsculas, sem espaços ou acentos)
package.name = residenciaquestoes

# Domínio do pacote (gera br.com.residencia.residenciaquestoes)
package.domain = br.com.residencia

# Pasta raiz onde está o main.py
source.dir = .

# Extensões incluídas no APK
source.include_exts = py,png,jpg,kv,atlas,json,ttf

# Diretórios e arquivos locais excluídos do APK
source.exclude_dirs = tests, bin, .venv, .git, .github, .buildozer, __pycache__
source.exclude_patterns = desempenho.json, progresso_quiz.db, *.db, .env

# Versão do aplicativo
version = 1.0.9

# Dependências empacotadas no Android (Kivy 2.3.2 + KivyMD 2.0 + asynckivy 0.6.x compatível)
requirements = python3,kivy==2.3.2,https://github.com/kivymd/KivyMD/archive/master.zip,materialyoucolor,materialshapes,pillow,filetype,docutils,pygments,asynckivy==0.6.4,asyncgui==0.6.3,exceptiongroup,pyjnius,android

# Orientação vertical fixa (retrato)
orientation = portrait

# 0 = mostra barra de status do celular; 1 = tela cheia ocultando barra superior
fullscreen = 0

# Configurações Android
android.api = 35
android.minapi = 24
android.ndk = 27c
android.accept_sdk_license = True
android.enable_androidx = True

# Arquitetura 64-bit (compatível com celulares Android modernos e build mais rápido)
android.archs = arm64-v8a
android.allow_backup = True

# python-for-android
p4a.branch = develop
p4a.bootstrap = sdl2

[buildozer]

# Nível de log detalhado para facilitar diagnóstico no GitHub Actions
log_level = 2
warn_on_root = 1

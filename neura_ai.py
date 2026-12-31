import os, sys, json, subprocess, threading, urllib.request, urllib.error, shutil
from pathlib import Path
from datetime import datetime
from PySide6.QtCore import Qt, Signal, QObject
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QTextEdit, QLineEdit, QComboBox, QFileDialog, QMessageBox,
    QTabWidget, QListWidget, QSplitter, QProgressBar)

APP_NAME = "NEURA AI"
DATA = Path(os.environ.get("APPDATA", str(Path.home()))) / "NEURA AI"
PROJECTS = DATA / "Projects"
CONFIG = DATA / "config.json"
DATA.mkdir(parents=True, exist_ok=True)
PROJECTS.mkdir(parents=True, exist_ok=True)

PROFILES = {
    "1.20.1": {"minecraft":"1.20.1", "loader":"0.15.11", "loom":"1.7-SNAPSHOT", "java":"17"},
    "1.21.1": {"minecraft":"1.21.1", "loader":"0.16.10", "loom":"1.9-SNAPSHOT", "java":"21"},
    "1.21.4": {"minecraft":"1.21.4", "loader":"0.16.10", "loom":"1.9-SNAPSHOT", "java":"21"},
}

def read_config():
    try: return json.loads(CONFIG.read_text(encoding="utf-8"))
    except Exception: return {"api_url":"https://api.openai.com/v1/chat/completions","model":"gpt-4o-mini","api_key":""}

def write_config(c): CONFIG.write_text(json.dumps(c, indent=2), encoding="utf-8")

def safe_name(s):
    out = "".join(ch if ch.isalnum() or ch in "_-" else "_" for ch in s.strip())
    return out[:48] or "MonMod"

def create_project(name, version):
    p = PROJECTS / safe_name(name)
    if p.exists(): raise FileExistsError("Un projet porte déjà ce nom.")
    p.mkdir(parents=True)
    profile = PROFILES[version]
    (p/"src/main/java/com/neura/mod").mkdir(parents=True)
    (p/"src/main/resources").mkdir(parents=True)
    (p/"settings.gradle").write_text(f"pluginManagement {{ repositories {{ maven {{ url = 'https://maven.fabricmc.net/' }} gradlePluginPortal() mavenCentral() }} }}\ndependencyResolutionManagement {{ repositoriesMode.set(RepositoriesMode.FAIL_ON_PROJECT_REPOS); repositories {{ mavenCentral(); maven {{ url = 'https://maven.fabricmc.net/' }} }} }}\nrootProject.name = '{safe_name(name)}'\n", encoding="utf-8")
    (p/"build.gradle").write_text(f"""plugins {{
    id 'fabric-loom' version '{profile['loom']}'
    id 'maven-publish'
}}
version = '1.0.0'
group = 'com.neura'
base {{ archivesName = '{safe_name(name).lower()}' }}
repositories {{ maven {{ url = 'https://maven.fabricmc.net/' }} mavenCentral() }}
dependencies {{
    minecraft 'com.mojang:minecraft:{version}'
    mappings 'net.fabricmc:yarn:{version}+build.3:v2'
    modImplementation 'net.fabricmc:fabric-loader:{profile['loader']}'
    modImplementation 'net.fabricmc.fabric-api:fabric-api:0.115.1+{version}'
}}
processResources {{
    inputs.property 'version', project.version
    filesMatching('fabric.mod.json') {{ expand 'version': project.version }}
}}
""", encoding="utf-8")
    (p/"gradle.properties").write_text("org.gradle.jvmargs=-Xmx2G\norg.gradle.parallel=true\n", encoding="utf-8")
    (p/"src/main/resources/fabric.mod.json").write_text(json.dumps({
        "schemaVersion":1,"id":safe_name(name).lower()[:32],"version":"${version}",
        "name":name,"description":"Mod créé avec NEURA AI V4","authors":["NEURA AI"],
        "environment":"*","entrypoints":{"main":["com.neura.mod.Main"]},
        "depends":{"fabricloader":">=0.15.0","minecraft":f"~{version}","java":f">={profile['java']}"}
    }, indent=2), encoding="utf-8")
    (p/"src/main/java/com/neura/mod/Main.java").write_text("""package com.neura.mod;
import net.fabricmc.api.ModInitializer;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
public class Main implements ModInitializer {
    public static final Logger LOGGER = LoggerFactory.getLogger("neura-mod");
    @Override public void onInitialize() { LOGGER.info("Mod initialisé avec NEURA AI !"); }
}
""", encoding="utf-8")
    (p/"README_NEURA.txt").write_text(f"Projet {name}\\nMinecraft {version} / Fabric\\nOuvrir ce dossier dans un IDE Java ou compiler avec Gradle installé.\\n", encoding="utf-8")
    return p

class Bus(QObject):
    log = Signal(str)
    done = Signal(str)

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("NEURA AI V4 — Atelier de mods Minecraft")
        self.resize(1120, 760)
        self.cfg = read_config()
        self.current = None
        self.bus = Bus()
        self.bus.log.connect(self.append_log)
        self.bus.done.connect(self.finished)
        self.setStyleSheet("""
        QMainWindow, QWidget { background:#101522; color:#e8eefc; }
        QLabel { color:#e8eefc; }
        QPushButton { background:#635bff; color:white; border:0; border-radius:8px; padding:10px 15px; font-weight:600; }
        QPushButton:hover { background:#7b75ff; }
        QLineEdit,QComboBox,QTextEdit,QListWidget { background:#192235; color:#f4f6ff; border:1px solid #34415d; border-radius:7px; padding:7px; }
        QTabWidget::pane { border:1px solid #34415d; }
        QTabBar::tab { background:#192235; padding:10px 18px; }
        QTabBar::tab:selected { background:#635bff; }
        """)
        root = QWidget(); self.setCentralWidget(root); layout = QVBoxLayout(root)
        header = QHBoxLayout()
        logo = QLabel("◈ NEURA AI"); logo.setFont(QFont("Segoe UI", 22, QFont.Bold)); header.addWidget(logo)
        header.addWidget(QLabel("V4  •  Fabric Mod Studio")); header.addStretch()
        self.status = QLabel("Prêt"); header.addWidget(self.status)
        layout.addLayout(header)
        tabs = QTabWidget(); layout.addWidget(tabs)
        home = QWidget(); hl = QVBoxLayout(home)
        hl.addWidget(QLabel("Créer un nouveau mod"))
        row = QHBoxLayout(); self.name = QLineEdit("MonPremierMod"); self.name.setPlaceholderText("Nom du mod")
        self.version = QComboBox(); self.version.addItems(PROFILES.keys())
        row.addWidget(QLabel("Nom")); row.addWidget(self.name,2); row.addWidget(QLabel("Minecraft")); row.addWidget(self.version)
        self.create_btn = QPushButton("Créer le projet"); self.create_btn.clicked.connect(self.create_clicked); row.addWidget(self.create_btn)
        hl.addLayout(row)
        hl.addWidget(QLabel("Demande à NEURA AI"))
        self.prompt = QTextEdit(); self.prompt.setPlaceholderText("Exemple : crée un item nommé cristal_neura avec une texture placeholder et enregistre-le dans le mod...")
        hl.addWidget(self.prompt,2)
        actions = QHBoxLayout()
        self.generate_btn = QPushButton("Générer le code avec l'IA"); self.generate_btn.clicked.connect(self.generate_clicked)
        self.build_btn = QPushButton("Compiler le .jar"); self.build_btn.clicked.connect(self.build_clicked)
        self.open_btn = QPushButton("Ouvrir le dossier"); self.open_btn.clicked.connect(self.open_project)
        actions.addWidget(self.generate_btn); actions.addWidget(self.build_btn); actions.addWidget(self.open_btn)
        hl.addLayout(actions)
        tabs.addTab(home,"Atelier")
        settings = QWidget(); sl = QVBoxLayout(settings)
        sl.addWidget(QLabel("Configuration du fournisseur IA compatible OpenAI"))
        self.api_url = QLineEdit(self.cfg.get("api_url","")); self.model = QLineEdit(self.cfg.get("model",""))
        self.api_key = QLineEdit(self.cfg.get("api_key","")); self.api_key.setEchoMode(QLineEdit.Password)
        for label, widget in [("URL Chat Completions",self.api_url),("Modèle",self.model),("Clé API (gardée localement)",self.api_key)]:
            sl.addWidget(QLabel(label)); sl.addWidget(widget)
        save = QPushButton("Enregistrer la configuration"); save.clicked.connect(self.save_settings); sl.addWidget(save)
        sl.addWidget(QLabel("La clé API peut entraîner des frais selon le fournisseur. Ne la partage pas."))
        tabs.addTab(settings,"Paramètres")
        logs = QWidget(); ll = QVBoxLayout(logs); self.log = QTextEdit(); self.log.setReadOnly(True); ll.addWidget(self.log); tabs.addTab(logs,"Journal")
        self.append_log("NEURA AI V4 démarré. Crée un projet Fabric pour commencer.")

    def append_log(self, s): self.log.append(f"[{datetime.now().strftime('%H:%M:%S')}] {s}")
    def save_settings(self):
        self.cfg={"api_url":self.api_url.text().strip(),"model":self.model.text().strip(),"api_key":self.api_key.text().strip()}
        write_config(self.cfg); self.append_log("Configuration enregistrée localement."); self.status.setText("Paramètres enregistrés")
    def create_clicked(self):
        try:
            self.current=create_project(self.name.text(),self.version.currentText())
            self.append_log(f"Projet créé : {self.current}"); self.status.setText("Projet prêt")
        except Exception as e: QMessageBox.critical(self,"Création impossible",str(e))
    def open_project(self):
        if self.current and self.current.exists(): os.startfile(str(self.current))
        else: QMessageBox.information(self,"Projet","Crée d'abord un projet.")
    def generate_clicked(self):
        if not self.current:
            QMessageBox.information(self,"Projet","Crée d'abord un projet."); return
        prompt=self.prompt.toPlainText().strip()
        if not prompt: return
        self.save_settings()
        if not self.cfg["api_key"]:
            QMessageBox.warning(self,"Clé API manquante","Ajoute une clé API dans Paramètres, ou écris le code manuellement dans le dossier du projet."); return
        self.status.setText("Génération en cours…"); self.generate_btn.setEnabled(False)
        threading.Thread(target=self.call_ai,args=(prompt,),daemon=True).start()
    def call_ai(self,prompt):
        try:
            system=("Tu es NEURA AI, assistant de développement de mods Minecraft Java Fabric. "
            "Réponds uniquement avec des fichiers à créer/modifier dans src/main/java ou src/main/resources. "
            "Format strict: pour chaque fichier, écris une ligne ###FILE: chemin/relatif puis le contenu dans un bloc ```java, ```json ou ```text. "
            "Ne modifie jamais build.gradle, settings.gradle ou des scripts. Utilise Fabric API et précise les limites si une API est incertaine.")
            payload={"model":self.cfg["model"],"messages":[{"role":"system","content":system},{"role":"user","content":prompt}],"temperature":0.2}
            data=json.dumps(payload).encode()
            req=urllib.request.Request(self.cfg["api_url"],data=data,headers={"Authorization":"Bearer "+self.cfg["api_key"],"Content-Type":"application/json"})
            with urllib.request.urlopen(req,timeout=120) as r: result=json.loads(r.read().decode())
            content=result["choices"][0]["message"]["content"]
            import re
            blocks=re.split(r"(?m)^###FILE:\s*(.+?)\s*$",content)
            count=0
            for i in range(1,len(blocks),2):
                rel=blocks[i].strip().replace("\\","/")
                if rel.startswith("/") or ".." in Path(rel).parts: continue
                if not (rel.startswith("src/main/java/") or rel.startswith("src/main/resources/")): continue
                body=blocks[i+1]
                body=re.sub(r"^\s*```[a-zA-Z0-9_-]*\s*\n","",body)
                body=re.sub(r"\n```\s*$","",body.strip())
                dest=(self.current/rel).resolve()
                if self.current.resolve() not in dest.parents: continue
                dest.parent.mkdir(parents=True,exist_ok=True); dest.write_text(body,encoding="utf-8"); count+=1
            self.bus.log.emit(f"IA : {count} fichier(s) écrit(s). Vérifie le code avant compilation.")
            self.bus.done.emit("Génération terminée.")
        except Exception as e: self.bus.log.emit("Erreur IA : "+str(e)); self.bus.done.emit("Échec de la génération.")
    def finished(self,msg):
        self.status.setText(msg); self.generate_btn.setEnabled(True)
    def build_clicked(self):
        if not self.current:
            QMessageBox.information(self,"Projet","Crée d'abord un projet."); return
        if not shutil_which("gradle"):
            QMessageBox.warning(self,"Gradle introuvable","Gradle n'est pas installé ou absent du PATH. Installe Gradle et un JDK compatible, puis réessaie."); return
        self.build_btn.setEnabled(False); self.status.setText("Compilation…")
        threading.Thread(target=self.run_build,daemon=True).start()
    def run_build(self):
        try:
            proc=subprocess.run(["gradle","clean","build"],cwd=self.current,capture_output=True,text=True,timeout=900)
            self.bus.log.emit(proc.stdout[-12000:] if proc.stdout else "")
            if proc.stderr: self.bus.log.emit(proc.stderr[-6000:])
            jars=list((self.current/"build/libs").glob("*.jar")) if proc.returncode==0 else []
            if jars:
                target=self.current/(self.current.name+".jar"); shutil.copy2(jars[0],target)
                self.bus.log.emit(f"JAR créé : {target}")
                self.bus.done.emit("Compilation terminée.")
            else: self.bus.done.emit("Compilation échouée — voir le journal.")
        except Exception as e: self.bus.log.emit(str(e)); self.bus.done.emit("Erreur de compilation.")
        finally: self.build_btn.setEnabled(True)

def shutil_which(cmd):
    import shutil
    return shutil.which(cmd)

if __name__=="__main__":
    app=QApplication(sys.argv); w=MainWindow(); w.show(); sys.exit(app.exec())

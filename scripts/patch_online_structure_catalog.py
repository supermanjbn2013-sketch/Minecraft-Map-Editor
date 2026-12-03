#!/usr/bin/env python3
"""Add an HTTPS online .mcstructure catalog and validated Structure Library import."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
UP=ROOT/"upstream"/"BedrockMap"
header=r"""#ifndef BEDROCKMAP_ONLINESTRUCTURECATALOG_H
#define BEDROCKMAP_ONLINESTRUCTURECATALOG_H
#include <QObject>
#include <QVariantList>
#include <QNetworkAccessManager>
#include <QNetworkReply>
#include <QJsonArray>
class OnlineStructureCatalog final : public QObject {
 Q_OBJECT
 Q_PROPERTY(QVariantList structures READ structures NOTIFY structuresChanged)
 Q_PROPERTY(bool loading READ loading NOTIFY loadingChanged)
 Q_PROPERTY(bool downloading READ downloading NOTIFY downloadingChanged)
 Q_PROPERTY(QString status READ status NOTIFY statusChanged)
public:
 explicit OnlineStructureCatalog(QObject* parent=nullptr);
 QVariantList structures() const;
 bool loading() const{return loading_;}
 bool downloading() const{return downloading_;}
 QString status() const{return status_;}
 Q_INVOKABLE void refreshCatalog();
 Q_INVOKABLE void downloadStructure(const QString& id);
signals:
 void structuresChanged(); void loadingChanged(); void downloadingChanged(); void statusChanged();
private:
 void setStatus(const QString&); void setLoading(bool); void setDownloading(bool);
 QNetworkAccessManager network_; QJsonArray catalog_; QNetworkReply* activeReply_{nullptr};
 QString activeTitle_,activeCategory_,activeTempPath_; QByteArray activeBytes_;
 bool loading_{false},downloading_{false}; QString status_;
};
#endif
"""
source=r"""#include "controller/onlinestructurecatalog.h"
#include "controller/structurelibrary.h"
#include "controller/appcontroller.h"
#include <QDir>
#include <QFile>
#include <QJsonDocument>
#include <QJsonObject>
#include <QNetworkRequest>
#include <QNetworkReply>
#include <QRegularExpression>
#include <QSaveFile>
#include <QStandardPaths>
#include <QUrl>
#include <QSharedPointer>
#include <QSet>
#include <QTimer>
namespace {
const QUrl catalogUrl(QStringLiteral("https://raw.githubusercontent.com/supermanjbn2013-sketch/Minecraft-Map-Editor/main/catalog/structures.json"));
const QSet<QString> categories{QStringLiteral("house"),QStringLiteral("castle"),QStringLiteral("mansion"),QStringLiteral("village"),QStringLiteral("city"),QStringLiteral("tower"),QStringLiteral("modern"),QStringLiteral("medieval"),QStringLiteral("other")};
bool validUrl(const QUrl& u){return u.isValid()&&u.scheme()==QStringLiteral("https")&&!u.host().isEmpty()&&u.userInfo().isEmpty();}
}
OnlineStructureCatalog::OnlineStructureCatalog(QObject* p):QObject(p){QTimer::singleShot(0,this,&OnlineStructureCatalog::refreshCatalog);}
QVariantList OnlineStructureCatalog::structures()const{QVariantList a;for(const auto& v:catalog_)if(v.isObject())a.append(v.toObject().toVariantMap());return a;}
void OnlineStructureCatalog::setStatus(const QString& s){if(status_==s)return;status_=s;emit statusChanged();}
void OnlineStructureCatalog::setLoading(bool v){if(loading_==v)return;loading_=v;emit loadingChanged();}
void OnlineStructureCatalog::setDownloading(bool v){if(downloading_==v)return;downloading_=v;emit downloadingChanged();}
void OnlineStructureCatalog::refreshCatalog(){
 if(loading_||downloading_)return;setLoading(true);setStatus(tr("Loading online structure catalog…"));
 QNetworkRequest req(catalogUrl);req.setAttribute(QNetworkRequest::RedirectPolicyAttribute,QNetworkRequest::NoLessSafeRedirectPolicy);req.setTransferTimeout(30000);
 auto* reply=network_.get(req);auto bytes=QSharedPointer<QByteArray>::create();
 connect(reply,&QNetworkReply::readyRead,this,[reply,bytes]{auto b=reply->readAll();if(bytes->size()>1024*1024-b.size()){reply->setProperty("catalogTooLarge",true);reply->abort();}else bytes->append(b);});
 connect(reply,&QNetworkReply::finished,this,[this,reply,bytes]{
  auto tail=reply->readAll();if(bytes->size()>1024*1024-tail.size())reply->setProperty("catalogTooLarge",true);else bytes->append(tail);
  auto err=reply->error();auto msg=reply->errorString();bool big=reply->property("catalogTooLarge").toBool();reply->deleteLater();setLoading(false);
  if(big){setStatus(tr("Structure catalog exceeds 1 MiB."));return;}if(err!=QNetworkReply::NoError){setStatus(tr("Structure catalog unavailable: %1").arg(msg));return;}
  QJsonParseError pe;auto doc=QJsonDocument::fromJson(*bytes,&pe);
  if(pe.error!=QJsonParseError::NoError||!doc.isObject()||doc.object().value(QStringLiteral("schemaVersion")).toInt(-1)!=1||!doc.object().value(QStringLiteral("structures")).isArray()){setStatus(tr("Online structure catalog format is invalid."));return;}
  auto incoming=doc.object().value(QStringLiteral("structures")).toArray();if(incoming.size()>5000){setStatus(tr("Too many catalog entries."));return;}
  QSet<QString> ids;static const QRegularExpression rule(QStringLiteral("^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$"));
  for(const auto& v:incoming){if(!v.isObject()){setStatus(tr("Invalid catalog entry."));return;}auto x=v.toObject();QString id=x.value(QStringLiteral("id")).toString(),title=x.value(QStringLiteral("title")).toString(),creator=x.value(QStringLiteral("creator")).toString(),cat=x.value(QStringLiteral("category")).toString(),desc=x.value(QStringLiteral("description")).toString();QUrl url(x.value(QStringLiteral("downloadUrl")).toString());
   if(!rule.match(id).hasMatch()||ids.contains(id)||!x.value(QStringLiteral("title")).isString()||title.trimmed().isEmpty()||title.size()>120||!x.value(QStringLiteral("creator")).isString()||creator.trimmed().isEmpty()||creator.size()>80||!x.value(QStringLiteral("description")).isString()||desc.size()>1000||!categories.contains(cat)||!validUrl(url)){setStatus(tr("Invalid or duplicate online structure entry."));return;}ids.insert(id);
  }
  catalog_=incoming;emit structuresChanged();setStatus(catalog_.isEmpty()?tr("No online structures are published yet."):tr("%1 structures available.").arg(catalog_.size()));
 });
}
void OnlineStructureCatalog::downloadStructure(const QString& id){
 if(loading_||downloading_){setStatus(tr("Wait for the current operation to finish."));return;}
 QJsonObject item;for(const auto& v:catalog_){auto x=v.toObject();if(x.value(QStringLiteral("id")).toString()==id){item=x;break;}}
 QUrl url(item.value(QStringLiteral("downloadUrl")).toString());static const QRegularExpression rule(QStringLiteral("^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$"));
 if(item.isEmpty()||!rule.match(id).hasMatch()||!validUrl(url)){setStatus(tr("No valid HTTPS download for this structure."));return;}
 activeTitle_=item.value(QStringLiteral("title")).toString();activeCategory_=item.value(QStringLiteral("category")).toString();activeBytes_.clear();
 activeTempPath_=QDir(QStandardPaths::writableLocation(QStandardPaths::AppLocalDataLocation)).filePath(QStringLiteral("online-structure-")+id+QStringLiteral(".mcstructure"));
 setDownloading(true);setStatus(tr("Downloading %1…").arg(activeTitle_));QNetworkRequest req(url);req.setAttribute(QNetworkRequest::RedirectPolicyAttribute,QNetworkRequest::NoLessSafeRedirectPolicy);req.setTransferTimeout(120000);activeReply_=network_.get(req);
 connect(activeReply_,&QNetworkReply::readyRead,this,[this]{if(!activeReply_)return;auto b=activeReply_->readAll();if(activeBytes_.size()>64*1024*1024-b.size()){activeReply_->setProperty("tooLarge",true);activeReply_->abort();}else activeBytes_.append(b);});
 connect(activeReply_,&QNetworkReply::finished,this,[this]{
  auto* r=activeReply_;activeReply_=nullptr;auto tail=r->readAll();if(activeBytes_.size()>64*1024*1024-tail.size())r->setProperty("tooLarge",true);else activeBytes_.append(tail);
  QString net=r->error()==QNetworkReply::NoError?QString{}:r->errorString();bool big=r->property("tooLarge").toBool();r->deleteLater();
  if(!net.isEmpty()||big||activeBytes_.isEmpty()){QFile::remove(activeTempPath_);setStatus(big?tr("Structure exceeds 64 MiB."):(!net.isEmpty()?tr("Download failed: %1").arg(net):tr("Downloaded structure is empty.")));setDownloading(false);return;}
  QSaveFile out(activeTempPath_);if(!out.open(QIODevice::WriteOnly)||out.write(activeBytes_)!=activeBytes_.size()||!out.commit()){out.cancelWriting();QFile::remove(activeTempPath_);setStatus(tr("Could not save temporary structure."));setDownloading(false);return;}
  auto* app=qobject_cast<AppController*>(parent());QString imported=app?app->structureLibrary()->importStructure(QUrl::fromLocalFile(activeTempPath_),activeTitle_,activeCategory_):QString{};QString why=app?app->structureLibrary()->lastError():tr("App controller unavailable.");
  QFile::remove(activeTempPath_);activeBytes_.clear();setStatus(imported.isEmpty()?tr("Structure rejected: %1").arg(why):tr("%1 downloaded, validated and saved to My Structure Library.").arg(activeTitle_));setDownloading(false);
 });
}
"""
def write(path,data):
 p=UP/path
 if p.exists() and p.read_text(encoding="utf-8")!=data:raise SystemExit("Unexpected existing file: "+path)
 p.parent.mkdir(parents=True,exist_ok=True);p.write_text(data,encoding="utf-8")
write("src/include/controller/onlinestructurecatalog.h",header)
write("src/controller/onlinestructurecatalog.cpp",source)
h=UP/"src/include/controller/appcontroller.h";s=h.read_text(encoding="utf-8")
if '#include "controller/onlinestructurecatalog.h"' not in s:s=s.replace('#include "controller/structurelibrary.h"\n','#include "controller/structurelibrary.h"\n#include "controller/onlinestructurecatalog.h"\n',1)
if "Q_PROPERTY(OnlineStructureCatalog* onlineStructureCatalog READ onlineStructureCatalog CONSTANT)" not in s:s=s.replace("Q_PROPERTY(StructureLibrary* structureLibrary READ structureLibrary CONSTANT)\n","Q_PROPERTY(StructureLibrary* structureLibrary READ structureLibrary CONSTANT)\n    Q_PROPERTY(OnlineStructureCatalog* onlineStructureCatalog READ onlineStructureCatalog CONSTANT)\n",1)
if "OnlineStructureCatalog* onlineStructureCatalog()" not in s:s=s.replace("[[nodiscard]] StructureLibrary* structureLibrary() { return &structure_library_; }\n","[[nodiscard]] StructureLibrary* structureLibrary() { return &structure_library_; }\n    [[nodiscard]] OnlineStructureCatalog* onlineStructureCatalog() { return &online_structure_catalog_; }\n",1)
if "OnlineStructureCatalog online_structure_catalog_;" not in s:s=s.replace("StructureLibrary structure_library_;\n","StructureLibrary structure_library_;\n    OnlineStructureCatalog online_structure_catalog_;\n",1)
h.write_text(s,encoding="utf-8")
cpp=UP/"src/controller/appcontroller.cpp";s=cpp.read_text(encoding="utf-8")
if "online_structure_catalog_(this)" not in s:
 if "structure_library_(this)" in s:
  s=s.replace("structure_library_(this),","structure_library_(this),\n      online_structure_catalog_(this),",1)
 elif "notifications_(this)," in s:
  s=s.replace("notifications_(this),","structure_library_(this),\n      online_structure_catalog_(this),\n      notifications_(this),",1)
 else: raise SystemExit("AppController constructor initializer insertion point missing")
cpp.write_text(s,encoding="utf-8")
page=UP/"src/qml/WorldListPage.qml";qml=page.read_text(encoding="utf-8")
anchor='                    Text {\n                        visible: page.filteredStructureEntries.length === 0\n'
panel=r"""
                    Rectangle {
                        width: parent.width
                        radius: Theme.radiusMedium
                        color: Theme.surfaceAlt
                        implicitHeight: onlineStructureColumn.implicitHeight + Theme.gapMedium * 2
                        Column {
                            id: onlineStructureColumn
                            anchors.left: parent.left
                            anchors.right: parent.right
                            anchors.top: parent.top
                            anchors.margins: Theme.gapMedium
                            spacing: Theme.gapSmall
                            Row {
                                width: parent.width
                                spacing: Theme.gapSmall
                                Text {
                                    width: Math.max(0, parent.width - onlineStructureRefresh.width - Theme.gapSmall)
                                    text: qsTr("Online Structure Catalog")
                                    color: Theme.text
                                    font.pixelSize: Theme.fontMedium
                                    anchors.verticalCenter: parent.verticalCenter
                                }
                                Button { id: onlineStructureRefresh; text: qsTr("Refresh"); enabled: !App.onlineStructureCatalog.loading && !App.onlineStructureCatalog.downloading; onClicked: App.onlineStructureCatalog.refreshCatalog() }
                            }
                            Button {
                                width: parent.width
                                text: qsTr("Browse Structura — free Bedrock builds")
                                onClicked: Qt.openUrlExternally("https://structuramc.com/catalog")
                            }
                            Button {
                                width: parent.width
                                text: qsTr("Browse Bloxelizer — free .mcstructure exports")
                                onClicked: Qt.openUrlExternally("https://bloxelizer.com/schematics")
                            }
                            Button {
                                width: parent.width
                                text: qsTr("Browse MarkCraft — free community builds")
                                onClicked: Qt.openUrlExternally("https://markcraft.org/schematics/")
                            }
                            Button {
                                width: parent.width
                                text: qsTr("Browse Olivares Studios — curated builds")
                                onClicked: Qt.openUrlExternally("https://olivaresstudios.eu/builds/")
                            }
                            Button {
                                width: parent.width
                                text: qsTr("Import downloaded .mcstructure")
                                onClicked: structureLibraryImportDialog.open()
                            }
                            Text {
                                width: parent.width
                                text: qsTr("These are external creator libraries, not toy templates. Choose a build and download its Bedrock .mcstructure file where offered, then return here and import it. In My Structure Library, tap Place, adjust X/Y/Z, preview, then Confirm to place it in the open world. MarkCraft says its builds are free for personal worlds; Olivares Studios permits use in your own worlds. Credit creators when requested. This app does not scrape or redistribute their files.")
                                color: Theme.muted
                                wrapMode: Text.WordWrap
                                font.pixelSize: Theme.fontSmall
                            }
                            Text { width: parent.width; text: App.onlineStructureCatalog.status; color: Theme.muted; wrapMode: Text.WordWrap; font.pixelSize: Theme.fontSmall }
                            Repeater {
                                model: App.onlineStructureCatalog.structures
                                delegate: Row {
                                    required property var modelData
                                    width: onlineStructureColumn.width
                                    spacing: Theme.gapSmall
                                    Column {
                                        width: Math.max(0, parent.width - onlineStructureDownload.width - Theme.gapSmall)
                                        Text { width: parent.width; text: modelData.title; color: Theme.text; elide: Text.ElideRight }
                                        Text { width: parent.width; text: modelData.category + " · " + modelData.creator; color: Theme.muted; font.pixelSize: Theme.fontSmall; elide: Text.ElideRight }
                                        Text { width: parent.width; text: modelData.description; color: Theme.muted; font.pixelSize: Theme.fontSmall; wrapMode: Text.WordWrap; maximumLineCount: 2; elide: Text.ElideRight }
                                    }
                                    Button { id: onlineStructureDownload; text: qsTr("Download"); enabled: !App.onlineStructureCatalog.downloading && !App.onlineStructureCatalog.loading; anchors.verticalCenter: parent.verticalCenter; onClicked: App.onlineStructureCatalog.downloadStructure(modelData.id) }
                                }
                            }
                            Text { visible: App.onlineStructureCatalog.structures.length === 0 && !App.onlineStructureCatalog.loading; width: parent.width; text: qsTr("No online structures are published yet."); color: Theme.muted; font.pixelSize: Theme.fontSmall; wrapMode: Text.WordWrap }
                        }
                    }
"""
if "id: onlineStructureColumn" not in qml:
 if anchor not in qml:raise SystemExit("Structure library UI insertion point missing")
 qml=qml.replace(anchor,panel+"\n"+anchor,1)
page.write_text(qml,encoding="utf-8")
print("Online .mcstructure catalog and validated downloader integrated.")

package com.jabin.minecraftmapeditor

import android.net.Uri
import android.os.Bundle
import android.provider.OpenableColumns
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.ActivityResultLauncher
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.FolderOpen
import androidx.compose.material.icons.filled.SaveAlt
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.unit.dp
import androidx.lifecycle.lifecycleScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import java.io.BufferedInputStream
import java.io.File
import java.io.FileOutputStream
import java.util.zip.ZipEntry
import java.util.zip.ZipOutputStream

class MainActivity : ComponentActivity() {
    private var worldFolder by mutableStateOf<File?>(null)
    private var status by mutableStateOf("Open a .mcworld file to get started.")
    private var levelInfo by mutableStateOf<LevelDatReader.Result?>(null)
    private var busy by mutableStateOf(false)
    private var structureFiles by mutableStateOf<List<File>>(emptyList())
    private lateinit var createExport: ActivityResultLauncher<String>

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        worldFolder = WorldArchive.latestWorld(filesDir)
        structureFiles = listStructures()
        if (worldFolder != null) {
            status = "Saved world workspace restored."
            runCatching { LevelDatReader.read(File(worldFolder, "level.dat")) }.onSuccess { levelInfo = it }
        }
        createExport = registerForActivityResult(ActivityResultContracts.CreateDocument("application/octet-stream")) { uri ->
            if (uri == null) {
                status = "Export cancelled."
                busy = false
            } else {
                val source = worldFolder
                lifecycleScope.launch {
                    try {
                        requireNotNull(source) { "No world is loaded." }
                        withContext(Dispatchers.IO) {
                            contentResolver.openOutputStream(uri).use { raw ->
                                requireNotNull(raw) { "Unable to create output file." }
                                ZipOutputStream(raw).use { zip -> WorldArchive.writeZip(source, zip) }
                            }
                        }
                        status = "World exported successfully."
                    } catch (e: Exception) {
                        status = "Export failed: ${e.message ?: "unknown error"}"
                    } finally { busy = false }
                }
            }
        }
        setContent { EditorHome(
            worldFolder = worldFolder,
            status = status,
            levelInfo = levelInfo,
            busy = busy,
            structureFiles = structureFiles,
            onImport = { uri -> importWorld(uri) },
            onImportStructure = { uri -> importStructure(uri) },
            onExport = { exportWorld() }
        ) }
    }

    private fun listStructures(): List<File> =
        File(filesDir, "structures").listFiles()
            ?.filter { it.isFile && it.extension.equals("mcstructure", ignoreCase = true) }
            ?.sortedByDescending { it.lastModified() }
            ?: emptyList()

    private fun importStructure(uri: Uri) {
        lifecycleScope.launch {
            busy = true
            status = "Importing Bedrock structure file…"
            try {
                val saved = withContext(Dispatchers.IO) {
                    val root = File(filesDir, "structures").apply { mkdirs() }
                    val displayName = contentResolver.query(uri, arrayOf(OpenableColumns.DISPLAY_NAME), null, null, null)
                        ?.use { cursor -> if (cursor.moveToFirst()) cursor.getString(0) else null }
                        ?: "ImportedStructure.mcstructure"
                    val safeBase = displayName.substringAfterLast('/').substringAfterLast('\\')
                        .replace(Regex("[^A-Za-z0-9._ -]"), "_")
                        .ifBlank { "ImportedStructure.mcstructure" }
                    require(safeBase.endsWith(".mcstructure", ignoreCase = true)) {
                        "Choose a .mcstructure file."
                    }
                    val destination = File(root, "${System.currentTimeMillis()}_${safeBase}")
                    try {
                        contentResolver.openInputStream(uri).use { raw ->
                            requireNotNull(raw) { "Unable to read the selected structure." }
                            BufferedInputStream(raw).use { input ->
                                val header = ByteArray(3)
                                val read = input.read(header)
                                require(read == 3 && header[0].toInt() == 10) {
                                    "This file does not have a Bedrock little-endian NBT compound header."
                                }
                                val rootNameLength = (header[1].toInt() and 0xff) or ((header[2].toInt() and 0xff) shl 8)
                                require(rootNameLength <= 1024) { "Invalid NBT root name." }
                                FileOutputStream(destination).use { output ->
                                    output.write(header)
                                    var total = 3L
                                    val buffer = ByteArray(64 * 1024)
                                    while (true) {
                                        val count = input.read(buffer)
                                        if (count < 0) break
                                        total += count
                                        require(total <= 512L * 1024L * 1024L) {
                                            "Structure exceeds the 512 MB import safety limit."
                                        }
                                        output.write(buffer, 0, count)
                                    }
                                }
                            }
                        }
                        require(destination.length() > 3L) { "The selected structure file is empty." }
                        destination
                    } catch (error: Exception) {
                        destination.delete()
                        throw error
                    }
                }
                structureFiles = listStructures()
                status = "Structure imported into the local library: ${saved.name}. Block placement is not yet available in this editor build."
            } catch (e: Exception) {
                status = "Structure import failed: ${e.message ?: "unknown error"}"
            } finally { busy = false }
        }
    }

    private fun importWorld(uri: Uri) {
        lifecycleScope.launch {
            busy = true
            status = "Importing and checking world…"
            try {
                val folder = withContext(Dispatchers.IO) {
                    WorldArchive.import(this@MainActivity, uri, filesDir)
                }
                worldFolder = folder
                levelInfo = withContext(Dispatchers.IO) { LevelDatReader.read(File(folder, "level.dat")) }
                status = "World imported. Read-only level.dat metadata loaded. Original file is unchanged."
            } catch (e: Exception) {
                status = "Import failed: ${e.message ?: "unknown error"}"
            } finally { busy = false }
        }
    }

    private fun exportWorld() {
        if (worldFolder == null) { status = "Import a world first."; return }
        busy = true
        status = "Choose where to save the .mcworld file."
        createExport.launch("EditedWorld.mcworld")
    }
}

@Composable
private fun EditorHome(
    worldFolder: File?,
    status: String,
    levelInfo: LevelDatReader.Result?,
    busy: Boolean,
    structureFiles: List<File>,
    onImport: (Uri) -> Unit,
    onImportStructure: (Uri) -> Unit,
    onExport: () -> Unit
) {
    val worldPicker = rememberLauncherForActivityResult(ActivityResultContracts.OpenDocument()) { uri ->
        uri?.let(onImport)
    }
    val structurePicker = rememberLauncherForActivityResult(ActivityResultContracts.OpenDocument()) { uri ->
        uri?.let(onImportStructure)
    }
    val background = Color(0xFF101318)
    val panel = Color(0xFF1B2028)
    val accent = Color(0xFF78A96B)

    MaterialTheme(colorScheme = darkColorScheme(
        background = background,
        surface = panel,
        primary = accent,
        onBackground = Color(0xFFE9EDF2),
        onSurface = Color(0xFFE9EDF2)
    )) {
        Column(
            Modifier.fillMaxSize().background(background).padding(18.dp),
            verticalArrangement = Arrangement.spacedBy(14.dp)
        ) {
            Text("MINECRAFT MAP EDITOR", style = MaterialTheme.typography.titleLarge)
            Text("BEDROCK EDITION  •  WORLD WORKSPACE", color = Color(0xFF9AA5B4), style = MaterialTheme.typography.labelMedium)
            Card(colors = CardDefaults.cardColors(containerColor = panel), shape = RoundedCornerShape(14.dp)) {
                Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    Text(worldFolder?.name ?: "No world loaded", style = MaterialTheme.typography.titleMedium)
                    Text(status, color = Color(0xFFB6C0CC), style = MaterialTheme.typography.bodyMedium)
                    levelInfo?.let { info ->
                        Text("Level.dat format: ${info.formatVersion}  •  NBT bytes: ${info.declaredNbtBytes}", color = Color(0xFF9AA5B4), style = MaterialTheme.typography.labelSmall)
                        val worldName = info.values["LevelName"] ?: info.values["levelName"] ?: info.rootName
                        Text("World name: $worldName", color = Color(0xFFE9EDF2), style = MaterialTheme.typography.bodyMedium)
                        listOf("StorageVersion", "LastPlayed", "RandomSeed", "SpawnX", "SpawnY", "SpawnZ", "GameType", "Difficulty").forEach { key ->
                            info.values[key]?.let { value -> Text("$key: $value", color = Color(0xFFB6C0CC), style = MaterialTheme.typography.bodySmall) }
                        }
                    }
                }
            }
            Button(
                onClick = { worldPicker.launch(arrayOf("application/octet-stream", "application/zip", "*/*")) },
                enabled = !busy,
                modifier = Modifier.fillMaxWidth()
            ) {
                Icon(Icons.Default.FolderOpen, contentDescription = null)
                Spacer(Modifier.width(8.dp))
                Text("Import .mcworld")
            }
            OutlinedButton(
                onClick = onExport,
                enabled = !busy && worldFolder != null,
                modifier = Modifier.fillMaxWidth()
            ) {
                Icon(Icons.Default.SaveAlt, contentDescription = null)
                Spacer(Modifier.width(8.dp))
                Text("Export .mcworld")
            }
            Divider(color = Color(0xFF343B46))
            Text("STRUCTURE LIBRARY", style = MaterialTheme.typography.titleMedium)
            Text("Import .mcstructure files from Downloads or another app. Imported files are stored locally in this editor.", color = Color(0xFFB6C0CC), style = MaterialTheme.typography.bodySmall)
            Button(
                onClick = { structurePicker.launch(arrayOf("application/octet-stream", "*/*")) },
                enabled = !busy,
                modifier = Modifier.fillMaxWidth()
            ) {
                Icon(Icons.Default.FolderOpen, contentDescription = null)
                Spacer(Modifier.width(8.dp))
                Text("Import .mcstructure")
            }
            if (structureFiles.isEmpty()) {
                Text("No structures imported yet.", color = Color(0xFF9AA5B4), style = MaterialTheme.typography.bodySmall)
            } else {
                LazyColumn(
                    modifier = Modifier.fillMaxWidth().heightIn(max = 220.dp),
                    verticalArrangement = Arrangement.spacedBy(6.dp)
                ) {
                    items(structureFiles, key = { it.name }) { file ->
                        Card(colors = CardDefaults.cardColors(containerColor = panel)) {
                            Column(Modifier.fillMaxWidth().padding(10.dp)) {
                                Text(file.name.substringAfter('_'), style = MaterialTheme.typography.bodyMedium)
                                Text("${file.length() / 1024} KB • Stored in app structure library", color = Color(0xFF9AA5B4), style = MaterialTheme.typography.labelSmall)
                            }
                        }
                    }
                }
            }
            if (busy) LinearProgressIndicator(Modifier.fillMaxWidth())
            Card(
                modifier = Modifier.fillMaxWidth().weight(1f),
                colors = CardDefaults.cardColors(containerColor = panel)
            ) {
                Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    Text("EDITOR TOOLS", style = MaterialTheme.typography.titleSmall)
                    Text("World archive import/export and a local .mcstructure file library are available.", color = Color(0xFFB6C0CC))
                    Text("Structure files can be stored here, but inserting them into world chunks requires the Bedrock LevelDB and structure-placement engine, which is not implemented yet.",
                        color = Color(0xFFB6C0CC), style = MaterialTheme.typography.bodySmall)
                }
            }
            Text("Local processing • No account • No paid API", color = Color(0xFF7F8997), style = MaterialTheme.typography.labelSmall)
        }
    }
}

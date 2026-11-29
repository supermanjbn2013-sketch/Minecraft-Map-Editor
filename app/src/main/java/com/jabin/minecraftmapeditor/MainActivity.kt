package com.jabin.minecraftmapeditor

import android.net.Uri
import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.result.ActivityResultLauncher
import androidx.activity.compose.setContent
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.*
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
import java.io.File
import java.util.zip.ZipEntry
import java.util.zip.ZipOutputStream

class MainActivity : ComponentActivity() {
    private var worldFolder by mutableStateOf<File?>(null)
    private var status by mutableStateOf("Open a .mcworld file to get started.")
    private var levelInfo by mutableStateOf<LevelDatReader.Result?>(null)
    private var busy by mutableStateOf(false)
    private lateinit var createExport: ActivityResultLauncher<String>

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        worldFolder = WorldArchive.latestWorld(filesDir)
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
            onImport = { uri -> importWorld(uri) },
            onExport = { exportWorld() }
        ) }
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
    onImport: (Uri) -> Unit,
    onExport: () -> Unit
) {
    val picker = rememberLauncherForActivityResult(ActivityResultContracts.OpenDocument()) { uri ->
        uri?.let(onImport)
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
                onClick = { picker.launch(arrayOf("application/octet-stream", "application/zip", "*/*")) },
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
            if (busy) LinearProgressIndicator(Modifier.fillMaxWidth())
            Card(
                modifier = Modifier.fillMaxWidth().weight(1f),
                colors = CardDefaults.cardColors(containerColor = panel)
            ) {
                Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    Text("EDITOR TOOLS", style = MaterialTheme.typography.titleSmall)
                    Text("Persistent storage, streamed export and read-only world metadata inspection are implemented.", color = Color(0xFFB6C0CC))
                    Text("Next engine stage: Bedrock LevelDB and chunk decoding. Block edits remain disabled until database read/write and recovery tests pass.",
                        color = Color(0xFFB6C0CC), style = MaterialTheme.typography.bodySmall)
                }
            }
            Text("Local processing • No account • No paid API", color = Color(0xFF7F8997), style = MaterialTheme.typography.labelSmall)
        }
    }
}

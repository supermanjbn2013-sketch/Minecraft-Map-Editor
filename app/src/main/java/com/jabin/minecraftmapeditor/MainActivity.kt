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
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.FolderOpen
import androidx.compose.material.icons.filled.SaveAlt
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.unit.dp
import androidx.lifecycle.lifecycleScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import java.io.File
import java.io.FileOutputStream
import java.util.zip.ZipEntry
import java.util.zip.ZipInputStream
import java.util.zip.ZipOutputStream

class MainActivity : ComponentActivity() {
    private var worldFolder by mutableStateOf<File?>(null)
    private var status by mutableStateOf("Open a .mcworld file to get started.")
    private var busy by mutableStateOf(false)
    private var pendingExport: ByteArray? = null
    private lateinit var createExport: ActivityResultLauncher<String>

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        createExport = registerForActivityResult(ActivityResultContracts.CreateDocument("application/octet-stream")) { uri ->
            if (uri == null) {
                status = "Export cancelled."
                busy = false
            } else {
                lifecycleScope.launch {
                    try {
                        withContext(Dispatchers.IO) {
                            contentResolver.openOutputStream(uri).use { out ->
                                requireNotNull(out) { "Unable to create output file." }
                                out.write(pendingExport ?: error("No export data."))
                            }
                        }
                        status = "World exported successfully."
                    } catch (e: Exception) {
                        status = "Export failed: ${e.message ?: "unknown error"}"
                    } finally { pendingExport = null; busy = false }
                }
            }
        }
        setContent { EditorHome(
            worldFolder = worldFolder,
            status = status,
            busy = busy,
            onImport = { uri -> importWorld(uri) },
            onExport = { exportWorld() }
        ) }
    }

    private fun importWorld(uri: Uri) {
        lifecycleScope.launch {
            busy = true
            status = "Importing world…"
            try {
                val folder = withContext(Dispatchers.IO) {
                    val root = File(cacheDir, "worlds").apply { mkdirs() }
                    val destination = File(root, "world-${System.currentTimeMillis()}")
                    destination.mkdirs()
                    contentResolver.openInputStream(uri).use { input ->
                        requireNotNull(input) { "Unable to read selected file." }
                        ZipInputStream(input).use { zip ->
                            var entry = zip.nextEntry
                            while (entry != null) {
                                val output = File(destination, entry.name).canonicalFile
                                require(output.path.startsWith(destination.canonicalPath + File.separator)) {
                                    "Unsafe archive entry rejected."
                                }
                                if (entry.isDirectory) output.mkdirs() else {
                                    output.parentFile?.mkdirs()
                                    FileOutputStream(output).use { out -> zip.copyTo(out) }
                                }
                                zip.closeEntry()
                                entry = zip.nextEntry
                            }
                        }
                    }
                    destination
                }
                worldFolder = folder
                status = "World imported. Original file is unchanged."
            } catch (e: Exception) {
                status = "Import failed: ${e.message ?: "unknown error"}"
            } finally { busy = false }
        }
    }

    private fun exportWorld() {
        val folder = worldFolder ?: run { status = "Import a world first."; return }
        lifecycleScope.launch {
            busy = true
            status = "Preparing export…"
            try {
                val bytes = withContext(Dispatchers.IO) {
                    val output = java.io.ByteArrayOutputStream()
                    ZipOutputStream(output).use { zip ->
                        folder.walkTopDown().filter { it.isFile }.forEach { file ->
                            val relative = file.relativeTo(folder).invariantSeparatorsPath
                            zip.putNextEntry(ZipEntry(relative))
                            file.inputStream().use { it.copyTo(zip) }
                            zip.closeEntry()
                        }
                    }
                    output.toByteArray()
                }
                pendingExport = bytes
                status = "Export is ready. Choose where to save the .mcworld file."
                createExport.launch("EditedWorld.mcworld")
            } catch (e: Exception) {
                status = "Export failed: ${e.message ?: "unknown error"}"
                busy = false
            }
        }
    }


}

@Composable
private fun EditorHome(
    worldFolder: File?,
    status: String,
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
                    Text("The world import/export foundation is in place.", color = Color(0xFFB6C0CC))
                    Text("2D map view • 3D view • block palette • terrain tools • structure copy/paste",
                        color = Color(0xFF7F8997), style = MaterialTheme.typography.bodySmall)
                    Spacer(Modifier.height(4.dp))
                    Text("Editing tools are not enabled yet. The next development stage adds safe Bedrock chunk reading before any world data is changed.",
                        color = Color(0xFFB6C0CC), style = MaterialTheme.typography.bodySmall)
                }
            }
            Text("Local processing • No account • No paid API", color = Color(0xFF7F8997), style = MaterialTheme.typography.labelSmall)
        }
    }
}

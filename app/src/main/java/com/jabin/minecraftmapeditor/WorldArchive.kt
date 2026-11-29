package com.jabin.minecraftmapeditor

import android.content.Context
import android.net.Uri
import java.io.File
import java.io.FileOutputStream
import java.util.UUID
import java.util.zip.ZipEntry
import java.util.zip.ZipInputStream
import java.util.zip.ZipOutputStream

/**
 * Safe, disk-backed .mcworld archive handling.
 * This class does not parse or modify Bedrock LevelDB data.
 */
internal object WorldArchive {
    private const val MAX_ENTRIES = 250_000
    private const val MAX_ENTRY_BYTES = 1L * 1024 * 1024 * 1024
    private const val MAX_TOTAL_BYTES = 8L * 1024 * 1024 * 1024

    fun latestWorld(filesDir: File): File? {
        val root = File(filesDir, "worlds")
        return root.listFiles()
            ?.filter { it.isDirectory && File(it, "level.dat").isFile && File(it, "db").isDirectory }
            ?.maxByOrNull { it.lastModified() }
    }

    fun import(context: Context, uri: Uri, filesDir: File): File {
        val root = File(filesDir, "worlds").apply { mkdirs() }
        val destination = File(root, "world-${System.currentTimeMillis()}-${UUID.randomUUID().toString().take(8)}")
        check(destination.mkdirs()) { "Unable to create workspace." }
        try {
            var entries = 0
            var totalBytes = 0L
            context.contentResolver.openInputStream(uri).use { input ->
                requireNotNull(input) { "Unable to read selected file." }
                ZipInputStream(input).use { zip ->
                    while (true) {
                        val entry = zip.nextEntry ?: break
                        entries++
                        require(entries <= MAX_ENTRIES) { "Archive contains too many files." }
                        val output = File(destination, entry.name).canonicalFile
                        val rootPath = destination.canonicalPath + File.separator
                        require(output.path.startsWith(rootPath)) { "Unsafe archive path rejected." }
                        if (entry.isDirectory) {
                            output.mkdirs()
                        } else {
                            output.parentFile?.mkdirs()
                            var entryBytes = 0L
                            FileOutputStream(output).use { out ->
                                val buffer = ByteArray(DEFAULT_BUFFER_SIZE)
                                while (true) {
                                    val count = zip.read(buffer)
                                    if (count < 0) break
                                    entryBytes += count
                                    totalBytes += count
                                    require(entryBytes <= MAX_ENTRY_BYTES) { "A file in this archive is too large." }
                                    require(totalBytes <= MAX_TOTAL_BYTES) { "World archive exceeds the 8 GB safety limit." }
                                    out.write(buffer, 0, count)
                                }
                            }
                        }
                        zip.closeEntry()
                    }
                }
            }
            require(File(destination, "level.dat").isFile) { "This archive has no root level.dat; it may not be a Bedrock world export." }
            require(File(destination, "db").isDirectory) { "This archive has no Bedrock db folder." }
            File(root, "active-world.txt").writeText(destination.name)
            return destination
        } catch (error: Exception) {
            destination.deleteRecursively()
            throw error
        }
    }

    fun writeZip(folder: File, zip: ZipOutputStream) {
        val root = folder.canonicalFile
        val files = root.walkTopDown().filter { it.isFile }.toList()
        for (file in files) {
            val canonical = file.canonicalFile
            require(canonical.path.startsWith(root.path + File.separator)) { "World contains an unsafe file path." }
            val relative = file.relativeTo(root).invariantSeparatorsPath
            zip.putNextEntry(ZipEntry(relative))
            file.inputStream().buffered().use { it.copyTo(zip) }
            zip.closeEntry()
        }
    }
}

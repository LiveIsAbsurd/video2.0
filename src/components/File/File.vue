<script setup>
    const props = defineProps({
        id: String
    })

    const privateKey = `-----BEGIN PGP PRIVATE KEY BLOCK-----

lFgEaJIdzRYJKwYBBAHaRw8BAQdAzYEPWGcIm5H+so+gtnnO7mVOj+TA0UI3g9lG
WdkT05QAAQDFqPBwCNz+fetZozUIIvmS9FwFD7XB4gLtWot/eLjlIhFEtANmZmaI
lgQTFgoAPhYhBA+zmNc396iDHNkwra5SZ4UKNnrMBQJokh3NAhsDBQkFpJZDBQsJ
CAcCBhUKCQgLAgQWAgMBAh4BAheAAAoJEK5SZ4UKNnrM5EEBAMrFDJyoiNhOvQjf
2lcuwbyNNLOZddrZqjpR7ZLLox/rAQCCwNEyVxIFMBwAXIeJXKQ5QVCzq6YW6r/K
kl+ozgXYDZxdBGiSHc0SCisGAQQBl1UBBQEBB0Ci14SsUCfcTyk4/icaBVfK9hua
7dP/Yo780uyzbyCXaQMBCAcAAP9NnF28r9LYgrOegbyglf0w7BvwtXZw8utVLXGG
+t9N2BSyiH4EGBYKACYWIQQPs5jXN/eogxzZMK2uUmeFCjZ6zAUCaJIdzQIbDAUJ
BaSWQwAKCRCuUmeFCjZ6zF56AQC4s71g1SA0KbETbm3HxFhvqB6OTxAEEmCfZzAd
KweS1QEAwaeBPieoEJV8KQKqQSyHmDyVdBbLxVnIu23H5goY5gs=
=I65U
-----END PGP PRIVATE KEY BLOCK-----`;

    import { openDB } from 'idb';
    import { onMounted, ref } from 'vue';
    import Player from '../Player/Player.vue';
    import * as openpgp from "openpgp";

    const downloadProgress = ref(0);
    const isDownloading = ref(false);
    const isDecrypting = ref(false);
    const downloadError = ref(null);
    const videoURL = ref(null);
    const decryptProgress = ref(null)

    const initDB = async () => {
        return await openDB('videoStorage', 1, {
            upgrade(db) {
                if (!db.objectStoreNames.contains('files')) {
                    db.createObjectStore('files', { keyPath: 'id' });
                }
            },
        });
    }

    const saveFile = async (id, fileData) => {
        try {
            const db = await initDB();
            await db.put('files', { id, data: fileData });
            console.log('Файл успешно сохранен');
            return true;
        } catch (error) {
            console.error('Ошибка сохранения файла:', error);
            downloadError.value = 'Ошибка сохранения файла';
            return false;
        }
    }

    const downloadFile = async (fileUrl, fileName) => {
        try {
            downloadProgress.value = 0;
            isDownloading.value = true;
            downloadError.value = null;

            const response = await fetch(fileUrl);
            
            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }

            const contentLength = response.headers.get('content-length');
            const totalBytes = parseInt(contentLength || '0', 10);
            let loadedBytes = 0;

            const reader = response.body.getReader();
            const chunks = [];

            while (true) {
                const { done, value } = await reader.read();
                
                if (done) break;

                chunks.push(value);
                loadedBytes += value.length;

                if (totalBytes > 0) {
                    downloadProgress.value = Math.round((loadedBytes / totalBytes) * 100);
                }
            }

            const blob = new Blob(chunks);
            const saveResult = await saveFile(fileName, blob);

            if (saveResult) {
                downloadProgress.value = 100;
                return blob;
            }

        } catch (error) {
            console.error('Ошибка загрузки файла:', error);
            downloadError.value = 'Ошибка загрузки файла';
        } finally {
            isDownloading.value = false;
        }

        return null;
    }

    const decryptFile = async (encryptedBlob) => {
        try {
            isDecrypting.value = true;

            const progressCallback = (progress) => {
                decryptProgress.value = Math.round(progress.fraction * 100);
            };
            
            // Читаем зашифрованные данные как ArrayBuffer
            const encryptedData = await new Response(encryptedBlob).arrayBuffer();
            
            // Загружаем приватный ключ
            const privateKeyObj = await openpgp.readPrivateKey({ 
                armoredKey: privateKey 
            });
            
            // Декодируем зашифрованные данные
            const message = await openpgp.readMessage({
                binaryMessage: new Uint8Array(encryptedData)
            });
            
            // Расшифровываем (без опции onProgress)
            const { data: decryptedData } = await openpgp.decrypt({
                message,
                decryptionKeys: privateKeyObj,
                format: 'binary',
                progressCallback: progressCallback
            });
            
            // Преобразуем в Blob
            return new Blob([decryptedData], { type: 'video/mp4' });
            
        } catch (error) {
            console.error('Ошибка расшифровки:', error);
            downloadError.value = 'Ошибка расшифровки файла';
            return null;
        } finally {
            isDecrypting.value = false;
        }
    }

    const DownloadOnMount = async () => {
        try {
            const db = await initDB();
            let fileData = await db.get('files', props.id);

            if (!fileData) {
                // Если файла нет, загружаем и расшифровываем
                const encryptedBlob = await downloadFile(
                    `http://127.0.0.1/files/${props.id}`,
                    props.id
                );
                
                if (!encryptedBlob) return;
                
                const decryptedBlob = await decryptFile(encryptedBlob);
                if (decryptedBlob) {
                    await saveFile(props.id, decryptedBlob);
                    videoURL.value = URL.createObjectURL(decryptedBlob);
                }
            } else {
                // Если файл уже есть, используем его
                videoURL.value = URL.createObjectURL(fileData.data);
            }
        } catch (error) {
            console.error('Ошибка в DownloadOnMount:', error);
            downloadError.value = 'Ошибка при обработке файла';
        }
    }

    async function clearAllFiles() {
        try {
            const db = await initDB();
            await db.clear('files');
            console.log('Все файлы удалены');
            return true;
        } catch (error) {
            console.error('Ошибка очистки:', error);
            return false;
        }
    }
    
    onMounted(() => DownloadOnMount());
</script>

<template>
    <div class="test">
        {{ isDownloading ? `Загрузка... ${downloadProgress}%` : 
           isDecrypting ? 'Расшифровка...' : 
           'Файл готов' }}
    </div>
    <div class="test">{{ decryptProgress }}</div>
    <div v-if="downloadError" class="error">{{ downloadError }}</div>
    <Player v-if="videoURL" :video-url="videoURL" />
</template>

<style scoped>
    .test {
        color: black;
        width: 50vh;
    }
    .error {
        color: red;
    }
</style>
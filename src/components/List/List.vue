<script setup>
    import styles from './List.module.scss';
    import { ref, onMounted } from 'vue';

    const filesList = ref(null)

    const fetchFiles = async () => {
        try {
            const response = await fetch('http://127.0.0.1:8000/getFiles')
            filesList.value = await response.json()
        } catch (error) {
            console.error('Ошибка запроса:', error)
            filesList.value = { error: 'Не удалось загрузить данные' }
        }
    }

    onMounted(fetchFiles)
</script>

<template>
    <div v-if="filesList" :class=styles.container>
        <router-link 
            :to="`list/${item.name}`"
            :class=styles.link
            v-for="item in filesList"
        >
            <img
                :src="`http://127.0.0.1/files/${item.name}`"
                :class=styles.item 
            >
            <div :class=styles.name>{{ item.name }}</div>
        </router-link>
    </div>
    <div v-else>Загрузка...</div>
</template>
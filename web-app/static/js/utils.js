// Utils Module - Shared Utility Functions
// 公共工具函数模块

const Utils = (function() {
    // ==================== DOM Helpers ====================
    function $(id) {
        return document.getElementById(id);
    }

    // ==================== String Helpers ====================
    function escapeHtml(text) {
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    }

    function escapeJsAttr(text) {
        // 用于 JavaScript 属性值的转义（避免单引号打断 onclick）
        return String(text)
            .replace(/'/g, "\\'")
            .replace(/"/g, '&quot;')
            .replace(/\n/g, '\\n')
            .replace(/\r/g, '\\r');
    }

    // ==================== Time Helpers ====================
    function formatTime(timestamp) {
        const date = new Date(timestamp);
        const now = new Date();
        const diff = now - date;

        if (diff < 60000) return '刚刚';
        if (diff < 3600000) return Math.floor(diff / 60000) + '分钟前';
        if (diff < 86400000) return Math.floor(diff / 3600000) + '小时前';
        return date.toLocaleDateString('zh-CN');
    }

    // ==================== Clipboard Helpers ====================
    function copyToClipboard(text) {
        navigator.clipboard.writeText(text).then(() => {
            showStatus('已复制到剪贴板！', 'success');
            setTimeout(() => showStatus('就绪', ''), 2000);
        }).catch(err => {
            showStatus('复制失败：' + err.message, 'error');
        });
    }

    // ==================== Status Helpers ====================
    function showStatus(message, type = '') {
        const statusEl = $('statusText');
        if (statusEl) {
            statusEl.textContent = message;
            statusEl.className = '';
            if (type) {
                statusEl.classList.add(type);
            }
        }
    }

    // ==================== Modal Helpers ====================
    function openModal(modalId) {
        const modal = $(modalId);
        if (modal) {
            modal.classList.add('show');
        }
    }

    function closeModal(modalId) {
        const modal = $(modalId);
        if (modal) {
            modal.classList.remove('show');
        }
    }

    // 点击遮罩关闭模态框
    function initModalBackdrop() {
        document.querySelectorAll('.modal').forEach(modal => {
            modal.addEventListener('click', (e) => {
                // 只有点击遮罩层本身（不是内容区域）才关闭
                if (e.target === modal) {
                    modal.classList.remove('show');
                }
            });
        });
    }

    // ESC 键关闭模态框
    function initModalEscape() {
        document.addEventListener('keydown', (e) => {
            if (e.key === 'Escape') {
                const openModal = document.querySelector('.modal.show');
                if (openModal) {
                    openModal.classList.remove('show');
                }
            }
        });
    }

    // ==================== API Helpers ====================
    async function apiGet(url) {
        const response = await fetch(url);
        return response.json();
    }

    async function apiPost(url, data) {
        const response = await fetch(url, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(data)
        });
        return response.json();
    }

    async function apiDelete(url) {
        const response = await fetch(url, { method: 'DELETE' });
        return response.json();
    }

    // ==================== Public API ====================
    return {
        $,
        escapeHtml,
        escapeJsAttr,
        formatTime,
        copyToClipboard,
        showStatus,
        openModal,
        closeModal,
        initModalBackdrop,
        initModalEscape,
        apiGet,
        apiPost,
        apiDelete
    };
})();

// Make Utils globally available
window.Utils = Utils;
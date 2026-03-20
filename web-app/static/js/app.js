// AI Prompt Generator - Web Version
// Frontend Interaction Logic

// ==================== Global State ====================
let currentStyle = '无';
let isGenerating = false;

// ==================== Utility Functions ====================
function $(id) {
    return document.getElementById(id);
}

function showStatus(message, type = 'loading') {
    const statusEl = $('statusText');
    statusEl.textContent = message;
    statusEl.className = '';
    statusEl.classList.add(type);
}

function copyToClipboard(text) {
    navigator.clipboard.writeText(text).then(() => {
        showStatus('已复制到剪贴板！', 'success');
        setTimeout(() => showStatus('就绪', ''), 2000);
    }).catch(err => {
        showStatus('复制失败：' + err.message, 'error');
    });
}

// ==================== Style Selection ====================
function initStyleButtons() {
    const styleButtons = $('styleButtons');
    styleButtons.addEventListener('click', (e) => {
        if (e.target.classList.contains('style-btn')) {
            // Remove active from all
            styleButtons.querySelectorAll('.style-btn').forEach(btn => btn.classList.remove('active'));
            // Add active to clicked
            e.target.classList.add('active');
            currentStyle = e.target.dataset.style;
        }
    });
}

// ==================== Generate Prompt ====================
async function generatePrompt() {
    if (isGenerating) return;

    const posText = $('posInput').value.trim();
    const negText = $('negInput').value.trim();

    if (!posText) {
        showStatus('请输入 Positive Prompt 描述', 'error');
        $('posInput').focus();
        return;
    }

    isGenerating = true;
    $('generateBtn').classList.add('loading');
    $('generateBtn').disabled = true;
    showStatus('正在生成...', 'loading');

    try {
        const response = await fetch('/api/generate', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                positive: posText,
                negative: negText,
                style: currentStyle
            })
        });

        const data = await response.json();

        if (data.success) {
            $('posOutput').value = data.positive;
            $('negOutput').value = data.negative || '';
            showStatus('生成成功！', 'success');
            // Reload history
            loadHistory();
        } else {
            showStatus('生成失败：' + data.error, 'error');
        }
    } catch (err) {
        // 改进错误提示
        let errorMsg = '生成失败，请稍后重试';
        if (err.message.includes('timeout') || err.message.includes('Response ended')) {
            errorMsg = '服务响应超时，请检查网络连接或 API 配置';
        } else if (err.message.includes('API Key') || err.message.includes('401')) {
            errorMsg = 'API Key 无效，请在设置中检查配置';
        } else if (err.message.includes('500')) {
            errorMsg = '服务器内部错误，请稍后重试';
        }
        showStatus(errorMsg, 'error');
    } finally {
        isGenerating = false;
        $('generateBtn').classList.remove('loading');
        $('generateBtn').disabled = false;
    }
}

// ==================== History Management ====================
async function loadHistory() {
    try {
        const filter = document.querySelector('input[name="filter"]:checked').value;
        const query = $('historySearch').value.trim();

        let url = '/api/history?filter=' + filter;
        if (query) url += '&q=' + encodeURIComponent(query);

        const response = await fetch(url);
        const items = await response.json();

        renderHistory(items);
        $('historyCount').textContent = '共 ' + items.length + ' 条';
    } catch (err) {
        console.error('Failed to load history:', err);
    }
}

function renderHistory(items) {
    const container = $('historyList');
    container.innerHTML = '';

    if (items.length === 0) {
        container.innerHTML = `
            <div class="empty-state">
                <div class="empty-state-icon">📦</div>
                <div class="empty-state-text">暂无历史记录</div>
                <div class="empty-state-hint">开始输入你的第一个中文描述，生成专属的 AI prompt 吧！</div>
                <button class="btn btn-primary" onclick="$('posInput').focus()">✨ 开始生成</button>
            </div>
        `;
        return;
    }

    items.forEach(item => {
        const div = document.createElement('div');
        div.className = 'history-item';
        div.innerHTML = `
            <div class="history-item-header">
                <div class="history-item-zh">${escapeHtml(item.input_zh)}</div>
                <div class="history-item-actions">
                    <button class="btn-icon" onclick="toggleFavorite('${item.id}')" title="收藏">
                        ${item.is_favorite ? '⭐' : '☆'}
                    </button>
                    <button class="btn-icon" onclick="deleteHistory('${item.id}')" title="删除">
                        🗑️
                    </button>
                </div>
            </div>
            <div class="history-item-en">${escapeHtml(item.output_en)}</div>
            <div class="history-item-meta">
                <span class="history-time">${formatTime(item.timestamp)}</span>
                <button class="btn-reuse" onclick="reuseHistory('${item.id}')">重用</button>
            </div>
        `;
        container.appendChild(div);
    });
}

function reuseHistory(id) {
    fetch('/api/history')
        .then(r => r.json())
        .then(items => {
            const item = items.find(i => i.id === id);
            if (item) {
                $('posInput').value = item.input_zh;
                $('posOutput').value = item.output_en;
                showStatus('已加载历史记录', 'success');
            }
        });
}

async function toggleFavorite(id) {
    try {
        await fetch(`/api/history/${id}/favorite`, { method: 'POST' });
        loadHistory();
    } catch (err) {
        console.error('Failed to toggle favorite:', err);
    }
}

async function deleteHistory(id) {
    if (!confirm('确定要删除这条记录吗？')) return;

    try {
        await fetch(`/api/history/${id}`, { method: 'DELETE' });
        loadHistory();
    } catch (err) {
        console.error('Failed to delete history:', err);
    }
}

async function clearHistory() {
    if (!confirm('确定要清空所有历史记录吗？（收藏将保留）')) return;

    try {
        await fetch('/api/history/clear', { method: 'POST' });
        loadHistory();
        showStatus('历史记录已清空', 'success');
    } catch (err) {
        console.error('Failed to clear history:', err);
    }
}

// ==================== Settings Modal ====================
function openSettings() {
    // Load current config
    fetch('/api/config')
        .then(r => r.json())
        .then(config => {
            $('apiProvider').value = config.api.provider;
            $('apiModel').value = config.api.model;
            $('addQualityTags').checked = config.prompt.add_quality_tags;
            $('qualityLevel').value = config.prompt.quality_level;
            $('qualityLevelValue').textContent = config.prompt.quality_level;
        });

    $('settingsModal').classList.add('show');
}

function closeModal(modalId) {
    $(modalId).classList.remove('show');
}

async function saveSettings() {
    const config = {
        provider: $('apiProvider').value,
        key: $('apiKey').value,
        model: $('apiModel').value,
        add_quality_tags: $('addQualityTags').checked,
        quality_level: parseInt($('qualityLevel').value)
    };

    try {
        const response = await fetch('/api/config', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(config)
        });

        const data = await response.json();
        if (data.success) {
            showStatus('设置已保存', 'success');
            closeModal('settingsModal');
        } else {
            showStatus('保存失败：' + data.error, 'error');
        }
    } catch (err) {
        showStatus('网络错误：' + err.message, 'error');
    }
}

async function testConnection() {
    const config = {
        key: $('apiKey').value,
        provider: $('apiProvider').value,
        model: $('apiModel').value
    };

    $('testResult').textContent = '正在测试...';
    $('testResult').style.color = 'var(--warning-color)';

    try {
        const response = await fetch('/api/config/test', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(config)
        });

        const data = await response.json();
        if (data.success) {
            $('testResult').textContent = '✅ 连接成功！';
            $('testResult').style.color = 'var(--success-color)';
        } else {
            $('testResult').textContent = '❌ ' + data.message;
            $('testResult').style.color = 'var(--danger-color)';
        }
    } catch (err) {
        $('testResult').textContent = '❌ 网络错误：' + err.message;
        $('testResult').style.color = 'var(--danger-color)';
    }
}

// ==================== Batch Generation Modal ====================
function openBatch() {
    $('batchModal').classList.add('show');
    updateBatchLineCount();
}

function updateBatchLineCount() {
    const text = $('batchInput').value.trim();
    const count = text ? text.split('\n').filter(line => line.trim()).length : 0;
    $('lineCount').textContent = '已输入 ' + count + ' 条';
}

async function startBatch() {
    const text = $('batchInput').value.trim();
    if (!text) {
        alert('请输入要生成的内容');
        return;
    }

    const lines = text.split('\n').filter(line => line.trim());
    const mode = $('batchMode').value;
    const concurrency = parseInt($('batchConcurrency').value);
    const style = $('batchStyle').value;

    $('startBatch').disabled = true;
    $('startBatch').textContent = '生成中...';
    $('progressSection').style.display = 'block';

    try {
        const response = await fetch('/api/batch', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ lines, mode, concurrency, style })
        });

        const data = await response.json();
        if (data.success) {
            renderBatchResults(data.results);
        } else {
            alert('生成失败：' + data.error);
        }
    } catch (err) {
        alert('网络错误：' + err.message);
    } finally {
        $('startBatch').disabled = false;
        $('startBatch').textContent = '✨ 开始生成';
    }
}

function renderBatchResults(results) {
    const container = $('resultsList');
    container.innerHTML = '';

    const successCount = results.filter(r => r.success).length;

    results.forEach((result, index) => {
        const div = document.createElement('div');
        div.className = `result-item ${result.success ? 'success' : 'error'}`;
        div.innerHTML = `
            <span class="result-icon">${result.success ? '✅' : '❌'}</span>
            <span class="result-input">${escapeHtml(result.input)}${result.success ? ' → ' + escapeHtml(result.output.substring(0, 50)) + '...' : ''}</span>
            ${result.success ? `<button class="btn btn-ghost" onclick="copyToClipboard(decodeURIComponent('${encodeURIComponent(result.output)}'))">📋</button>` : ''}
        `;
        container.appendChild(div);
    });

    $('progressFill').style.width = '100%';
    $('progressText').textContent = `✅ 完成！${successCount}/${results.length} 成功`;
}

// ==================== Copy Actions ====================
function copyPositive() {
    copyToClipboard($('posOutput').value);
}

function copyNegative() {
    copyToClipboard($('negOutput').value);
}

function copyAll() {
    const text = `Positive Prompt:\n${$('posOutput').value}\n\nNegative Prompt:\n${$('negOutput').value}`;
    copyToClipboard(text);
}

function clearText() {
    $('posInput').value = '';
    $('negInput').value = '';
    $('posOutput').value = '';
    $('negOutput').value = '';
    showStatus('已清空', 'success');
}

// ==================== Quick Tags ====================
function initQuickTags() {
    document.querySelectorAll('.quick-tag').forEach(tag => {
        tag.addEventListener('click', () => {
            const currentNeg = $('negInput').value;
            const tagText = tag.dataset.tag;
            if (!currentNeg.includes(tagText)) {
                $('negInput').value = currentNeg ? currentNeg + ', ' + tagText : tagText;
            }
        });
    });
}

// ==================== Keyboard Shortcuts ====================
function initKeyboardShortcuts() {
    document.addEventListener('keydown', (e) => {
        // Ctrl+Enter: Generate
        if (e.ctrlKey && e.key === 'Enter') {
            e.preventDefault();
            generatePrompt();
        }
        // Ctrl+H: Toggle sidebar
        if (e.ctrlKey && e.key === 'h') {
            e.preventDefault();
            $('sidebar').classList.toggle('collapsed');
        }
        // Ctrl+K: Open settings
        if (e.ctrlKey && e.key === 'k') {
            e.preventDefault();
            openSettings();
        }
        // Ctrl+B: Open batch
        if (e.ctrlKey && e.key === 'b') {
            e.preventDefault();
            openBatch();
        }
    });
}

// ==================== Helper Functions ====================
function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

function formatTime(timestamp) {
    const date = new Date(timestamp);
    const now = new Date();
    const diff = now - date;

    if (diff < 60000) return '刚刚';
    if (diff < 3600000) return Math.floor(diff / 60000) + '分钟前';
    if (diff < 86400000) return Math.floor(diff / 3600000) + '小时前';
    return date.toLocaleDateString('zh-CN');
}

// ==================== Sidebar Toggle ====================
function initSidebar() {
    $('toggleSidebar').addEventListener('click', () => {
        $('sidebar').classList.toggle('collapsed');
    });

    // 主内容区的打开侧边栏按钮
    const openSidebarBtn = $('openSidebar');
    if (openSidebarBtn) {
        openSidebarBtn.addEventListener('click', () => {
            $('sidebar').classList.remove('collapsed');
        });
    }

    $('historySearch').addEventListener('input', loadHistory);
    document.querySelectorAll('input[name="filter"]').forEach(radio => {
        radio.addEventListener('change', loadHistory);
    });

    $('clearHistory').addEventListener('click', clearHistory);
}

// ==================== Initialize ====================
document.addEventListener('DOMContentLoaded', () => {
    initStyleButtons();
    initQuickTags();
    initSidebar();
    initKeyboardShortcuts();
    loadHistory();

    // Button listeners
    $('generateBtn').addEventListener('click', generatePrompt);
    $('copyPos').addEventListener('click', copyPositive);
    $('copyNeg').addEventListener('click', copyNegative);
    $('copyAll').addEventListener('click', copyAll);
    $('clearText').addEventListener('click', clearText);
    $('openBatch').addEventListener('click', openBatch);
    $('openSettings').addEventListener('click', openSettings);
    $('openTemplates').addEventListener('click', () => TemplatesModule.openTemplatesModal());
    $('openWordbank').addEventListener('click', () => WordBankModule.openWordbankModal());
    $('saveSettings').addEventListener('click', saveSettings);
    $('testConnection').addEventListener('click', testConnection);
    $('startBatch').addEventListener('click', startBatch);
    $('batchInput').addEventListener('input', updateBatchLineCount);

    // Quality level slider
    $('qualityLevel').addEventListener('input', (e) => {
        $('qualityLevelValue').textContent = e.target.value;
    });
});

// ==================== Style Category Toggle ====================
function toggleStyleCategory(header) {
    const content = header.nextElementSibling;
    const isActive = content.classList.contains('show');

    // 关闭所有其他展开的项
    document.querySelectorAll('.style-category-content.show').forEach(c => {
        c.classList.remove('show');
        c.previousElementSibling.classList.remove('active');
    });

    // 如果当前不是激活状态，展开当前项
    if (!isActive) {
        content.classList.add('show');
        header.classList.add('active');
    }
}

// ==================== Style Selection ====================
function selectStyle(btn, styleName) {
    // 移除所有激活状态
    document.querySelectorAll('.style-btn').forEach(b => b.classList.remove('active'));
    // 激活当前按钮
    btn.classList.add('active');
    // 更新全局风格
    currentStyle = styleName;
    showStatus('已选择风格：' + styleName, 'success');
}

// AI Prompt Generator - Web Version
// Frontend Interaction Logic

// ==================== Utils Shortcuts ====================
const { $, showStatus, escapeHtml, formatTime, copyToClipboard, openModal, closeModal } = Utils;

// ==================== Global State ====================
let currentStyle = '无';
let isGenerating = false;
let lastGeneratedChinese = '';  // 记录最后生成的中文，用于评分
let selectedStyles = ['无'];  // 多风格选择列表

// ==================== Style Selection ====================
function initStyleButtons() {
    // 混合模式切换
    $('styleMixMode').addEventListener('change', (e) => {
        const isMixMode = e.target.checked;
        if (!isMixMode) {
            // 退出混合模式，只保留第一个风格
            selectedStyles = [selectedStyles[0] || '无'];
            updateSelectedStylesDisplay();
            // 清除所有选中状态，只保留第一个
            document.querySelectorAll('.style-btn').forEach(btn => btn.classList.remove('active'));
            const firstBtn = document.querySelector(`[data-style="${selectedStyles[0]}"]`);
            if (firstBtn) firstBtn.classList.add('active');
        }
    });
}

function updateSelectedStylesDisplay() {
    const container = $('selectedStyles');
    const list = $('selectedStylesList');

    // 过滤掉"无"
    const filteredStyles = selectedStyles.filter(s => s !== '无');

    if (filteredStyles.length > 0) {
        container.style.display = 'flex';
        list.innerHTML = filteredStyles.map(style =>
            `<span class="selected-style-tag">${escapeHtml(style)} <span class="remove" onclick="removeStyle('${escapeHtml(style)}')">×</span></span>`
        ).join('');
    } else {
        container.style.display = 'none';
    }

    // 更新 currentStyle（用于生成）
    currentStyle = selectedStyles.join(' + ');
}

function removeStyle(styleName) {
    selectedStyles = selectedStyles.filter(s => s !== styleName);
    const btn = $('styleButtons').querySelector(`[data-style="${styleName}"]`);
    if (btn) btn.classList.remove('active');
    updateSelectedStylesDisplay();
}

function clearStyleSelection() {
    selectedStyles = ['无'];
    $('styleButtons').querySelectorAll('.style-btn').forEach(btn => btn.classList.remove('active'));
    const noStyleBtn = $('styleButtons').querySelector('[data-style="无"]');
    if (noStyleBtn) noStyleBtn.classList.add('active');
    updateSelectedStylesDisplay();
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

    // 准备请求体
    const requestBody = {
        positive: posText,
        negative: negText,
        style: '无',
        styles: selectedStyles
    };

    try {
        const response = await fetch('/api/generate', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(requestBody)
        });

        const data = await response.json();

        if (data.success) {
            $('posOutput').value = data.positive;
            $('negOutput').value = data.negative || '';
            showStatus('生成成功！', 'success');

            // 记录生成的中文，显示评分按钮
            lastGeneratedChinese = posText;
            $('rateBtn').style.display = 'inline-flex';
            $('ratingSection').style.display = 'none';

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

// ==================== Rating ====================
async function ratePrompt() {
    const english = $('posOutput').value.trim();
    if (!english || !lastGeneratedChinese) {
        showStatus('请先生成 Prompt', 'error');
        return;
    }

    $('rateBtn').disabled = true;
    $('rateBtn').textContent = '评分中...';
    showStatus('正在评分...', 'loading');

    try {
        const response = await fetch('/api/rate', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                chinese: lastGeneratedChinese,
                english: english,
                style: currentStyle
            })
        });

        const data = await response.json();

        if (data.success) {
            displayRating(data.rating);
            showStatus('评分完成！', 'success');
        } else {
            showStatus('评分失败：' + data.error, 'error');
        }
    } catch (err) {
        showStatus('评分失败：' + err.message, 'error');
    } finally {
        $('rateBtn').disabled = false;
        $('rateBtn').textContent = '📊 评分';
    }
}

function displayRating(rating) {
    $('ratingSection').style.display = 'block';

    // 显示分数
    const scoreEl = $('ratingScore');
    scoreEl.textContent = rating.score + '/10';
    scoreEl.className = 'rating-score';
    if (rating.score >= 8) scoreEl.classList.add('high');
    else if (rating.score >= 6) scoreEl.classList.add('medium');
    else scoreEl.classList.add('low');

    // 显示优点
    const strengthsEl = $('ratingStrengths');
    strengthsEl.innerHTML = '';
    if (rating.strengths && rating.strengths.length > 0) {
        rating.strengths.forEach(s => {
            const li = document.createElement('li');
            li.textContent = s;
            strengthsEl.appendChild(li);
        });
    } else {
        strengthsEl.innerHTML = '<li>Prompt 结构清晰</li>';
    }

    // 显示建议
    const suggestionsEl = $('ratingSuggestions');
    suggestionsEl.innerHTML = '';
    if (rating.suggestions && rating.suggestions.length > 0) {
        rating.suggestions.forEach(s => {
            const li = document.createElement('li');
            li.textContent = s;
            suggestionsEl.appendChild(li);
        });
    } else {
        suggestionsEl.innerHTML = '<li>暂无改进建议</li>';
    }

    // 隐藏评分按钮
    $('rateBtn').style.display = 'none';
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
    const style = $('batchStyle').value;

    $('startBatch').disabled = true;
    $('startBatch').textContent = '生成中...';
    $('progressSection').style.display = 'block';
    $('progressFill').style.width = '0%';
    $('progressText').textContent = '正在连接...';
    $('resultsList').innerHTML = '';

    try {
        // 使用 SSE 实时进度
        const response = await fetch('/api/batch/stream', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ lines, style, mode: 'serial', concurrency: 1 })
        });

        const reader = response.body.getReader();
        const decoder = new TextDecoder();
        let buffer = '';

        while (true) {
            const { done, value } = await reader.read();
            if (done) break;

            buffer += decoder.decode(value, { stream: true });
            const lines_data = buffer.split('\n\n');
            buffer = lines_data.pop() || '';

            for (const line of lines_data) {
                if (line.startsWith('data: ')) {
                    try {
                        const data = JSON.parse(line.slice(6));
                        handleBatchEvent(data);
                    } catch (e) {
                        console.error('Parse error:', e);
                    }
                }
            }
        }

    } catch (err) {
        showStatus('网络错误：' + err.message, 'error');
    } finally {
        $('startBatch').disabled = false;
        $('startBatch').textContent = '✨ 开始生成';
    }
}

function handleBatchEvent(data) {
    if (data.type === 'start') {
        $('progressText').textContent = `开始生成 ${data.total} 条...`;
    } else if (data.type === 'progress') {
        // 更新进度条
        const percent = Math.round((data.index / data.total) * 100);
        $('progressFill').style.width = percent + '%';
        $('progressText').textContent = `进度: ${data.index}/${data.total} (${data.successCount} 成功, ${data.failCount} 失败)`;

        // 添加结果项
        const container = $('resultsList');
        const div = document.createElement('div');
        div.className = `result-item ${data.success ? 'success' : 'error'}`;
        div.innerHTML = `
            <span class="result-icon">${data.success ? '✅' : '❌'}</span>
            <span class="result-input">${escapeHtml(data.input)}${data.success ? ' → ' + escapeHtml(data.output) : ' → ' + escapeHtml(data.error || '失败')}</span>
        `;
        container.appendChild(div);

        // 滚动到最新
        container.scrollTop = container.scrollHeight;

    } else if (data.type === 'complete') {
        $('progressText').textContent = `✅ 完成！${data.successCount}/${data.total} 成功`;
        showStatus(`批量生成完成：${data.successCount} 成功，${data.failCount} 失败`, 'success');

    } else if (data.type === 'error') {
        $('progressText').textContent = '❌ 错误：' + data.message;
        showStatus('生成失败：' + data.message, 'error');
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

// ==================== A/B Compare ====================
const abStyles = ['写实照片', '动漫风格', '油画', '水彩画', '赛博朋克', '电影感', '3D 渲染', '幻想风格'];

function openABModal() {
    // 生成风格选择
    const container = $('abStyleSelect');
    container.innerHTML = abStyles.map(style => `
        <label class="ab-style-checkbox">
            <input type="checkbox" value="${style}" name="abStyle">
            <span>${style}</span>
        </label>
    `).join('');

    // 清空结果
    $('abResults').innerHTML = '';
    $('abLoading').style.display = 'none';

    openModal('abModal');
}

async function startABCompare() {
    const posText = $('posInput').value.trim();
    if (!posText) {
        showStatus('请先输入描述', 'error');
        return;
    }

    // 获取选中的风格
    const checkedStyles = [];
    document.querySelectorAll('input[name="abStyle"]:checked').forEach(cb => {
        checkedStyles.push(cb.value);
    });

    if (checkedStyles.length < 2) {
        showStatus('请至少选择 2 个风格进行对比', 'error');
        return;
    }

    if (checkedStyles.length > 3) {
        showStatus('最多选择 3 个风格进行对比', 'error');
        return;
    }

    $('startAB').disabled = true;
    $('startAB').textContent = '生成中...';
    $('abLoading').style.display = 'block';
    $('abProgressFill').style.width = '0%';
    $('abResults').innerHTML = '';

    try {
        const results = [];
        const total = checkedStyles.length;

        for (let i = 0; i < total; i++) {
            const style = checkedStyles[i];
            $('abProgressText').textContent = `正在生成 ${style}...`;
            $('abProgressFill').style.width = ((i + 1) / total * 100) + '%';

            const response = await fetch('/api/generate', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    positive: posText,
                    negative: '',
                    style: style,
                    styles: [style]
                })
            });

            const data = await response.json();
            if (data.success) {
                results.push({
                    style: style,
                    prompt: data.positive
                });
            } else {
                results.push({
                    style: style,
                    error: data.error
                });
            }
        }

        // 显示结果
        renderABResults(results, posText);
        $('abProgressText').textContent = '✅ 对比生成完成！';

    } catch (err) {
        showStatus('生成失败：' + err.message, 'error');
    } finally {
        $('startAB').disabled = false;
        $('startAB').textContent = '🔄 开始对比';
    }
}

function renderABResults(results, originalText) {
    const container = $('abResults');
    container.innerHTML = results.map((r, index) => `
        <div class="ab-result-card">
            <div class="ab-result-header">
                <span class="ab-result-style">${escapeHtml(r.style)}</span>
                <div class="ab-result-actions">
                    ${r.prompt ? `<button class="btn btn-sm" onclick="useABResult('${escapeHtml(r.style)}', \`${r.prompt.replace(/`/g, '\\`')}\`)">使用</button>` : ''}
                    ${r.prompt ? `<button class="btn btn-sm" onclick="copyToClipboard(\`${r.prompt.replace(/`/g, '\\`')}\`)">📋</button>` : ''}
                </div>
            </div>
            <div class="ab-result-content">
                ${r.prompt ? escapeHtml(r.prompt) : '<span style="color: var(--danger-color);">生成失败: ' + escapeHtml(r.error) + '</span>'}
            </div>
        </div>
    `).join('');
}

function useABResult(style, prompt) {
    $('posOutput').value = prompt;
    lastGeneratedChinese = $('posInput').value.trim();
    $('rateBtn').style.display = 'inline-flex';
    $('ratingSection').style.display = 'none';
    closeModal('abModal');
    showStatus(`已应用 ${style} 风格的生成结果`, 'success');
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
    $('rateBtn').style.display = 'none';
    $('ratingSection').style.display = 'none';
    lastGeneratedChinese = '';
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
// All helper functions are now in Utils module (utils.js)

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
    $('rateBtn').addEventListener('click', ratePrompt);
    $('abCompareBtn').addEventListener('click', openABModal);
    $('startAB').addEventListener('click', startABCompare);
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
    const isMixMode = $('styleMixMode').checked;

    if (isMixMode) {
        // 混合模式：切换选中状态
        if (btn.classList.contains('active')) {
            // 取消选中（至少保留一个）
            if (selectedStyles.length > 1) {
                btn.classList.remove('active');
                selectedStyles = selectedStyles.filter(s => s !== styleName);
                updateSelectedStylesDisplay();
            }
        } else {
            // 选中
            btn.classList.add('active');
            if (!selectedStyles.includes(styleName)) {
                selectedStyles.push(styleName);
            }
            updateSelectedStylesDisplay();
        }
    } else {
        // 单选模式
        document.querySelectorAll('.style-btn').forEach(b => b.classList.remove('active'));
        btn.classList.add('active');
        selectedStyles = [styleName];
        currentStyle = styleName;
    }
}

// AI Prompt Generator - Web Version
// Frontend Interaction Logic

// ==================== Utils Shortcuts ====================
const { $, showStatus, escapeHtml, formatTime, copyToClipboard, openModal, closeModal, initModalBackdrop, initModalEscape } = Utils;

// ==================== Global State ====================
let currentStyle = '无';
let isGenerating = false;
let lastGeneratedChinese = '';  // 记录最后生成的中文，用于评分
let selectedStyles = ['无'];  // 多风格选择列表
let stylesData = [];  // 风格数据

// ==================== Style Dropdown ====================
function initStyleDropdown() {
    // 从嵌入的 JSON 加载风格数据
    const stylesScript = document.getElementById('styles-data');
    if (stylesScript) {
        try {
            stylesData = JSON.parse(stylesScript.textContent);
            populateCategoryDropdown();
        } catch (e) {
            console.error('Failed to parse styles data:', e);
        }
    }

    // 混合模式切换
    $('styleMixMode').addEventListener('change', (e) => {
        const isMixMode = e.target.checked;
        if (!isMixMode) {
            // 退出混合模式，只保留第一个风格
            selectedStyles = [selectedStyles[0] || '无'];
            updateSelectedStylesDisplay();
        }
        updateStyleDropdownMode();
    });

    updateStyleDropdownMode();
}

function populateCategoryDropdown() {
    const categorySelect = $('styleCategorySelect');
    const categories = [...new Set(stylesData.map(s => s.category))];

    categorySelect.innerHTML = '<option value="">选择分类...</option>';
    categories.forEach(category => {
        const option = document.createElement('option');
        option.value = category;
        option.textContent = `${category} (${stylesData.filter(s => s.category === category).length})`;
        categorySelect.appendChild(option);
    });
}

function onStyleCategoryChange() {
    const categorySelect = $('styleCategorySelect');
    const styleSelect = $('styleNameSelect');
    const selectedCategory = categorySelect.value;

    if (!selectedCategory) {
        styleSelect.innerHTML = '<option value="">先选择分类</option>';
        styleSelect.disabled = true;
        return;
    }

    // 获取该分类下的所有风格
    const stylesInCategory = stylesData.filter(s => s.category === selectedCategory);

    styleSelect.innerHTML = '<option value="">选择风格...</option>';
    stylesInCategory.forEach(style => {
        const option = document.createElement('option');
        option.value = style.name;
        option.textContent = style.name;
        styleSelect.appendChild(option);
    });

    styleSelect.disabled = false;
}

function onStyleNameChange() {
    const styleSelect = $('styleNameSelect');
    const selectedStyle = styleSelect.value;

    if (!selectedStyle) return;

    const isMixMode = $('styleMixMode').checked;

    if (isMixMode) {
        // 混合模式：添加到已选列表
        if (!selectedStyles.includes(selectedStyle)) {
            selectedStyles.push(selectedStyle);
        }
        updateSelectedStylesDisplay();
    } else {
        // 单选模式
        selectedStyles = [selectedStyle];
        currentStyle = selectedStyle;
        updateCurrentStyleDisplay(selectedStyle);
    }
}

function updateCurrentStyleDisplay(styleName) {
    $('currentStyleName').textContent = styleName;
    // 更新风格说明
    const style = stylesData.find(s => s.name === styleName);
    if (style && style.description) {
        $('styleDescription').textContent = style.description;
        $('styleDescription').style.display = 'block';
    } else {
        $('styleDescription').style.display = 'none';
    }
}

function updateStyleDropdownMode() {
    const isMixMode = $('styleMixMode').checked;
    const selectedStyleDisplay = $('selectedStyleDisplay');

    if (isMixMode) {
        selectedStyleDisplay.style.display = 'none';
        $('selectedStyles').style.display = 'flex';
    } else {
        selectedStyleDisplay.style.display = 'flex';
        $('selectedStyles').style.display = 'none';
    }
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
    updateSelectedStylesDisplay();
}

function clearStyleSelection() {
    selectedStyles = ['无'];
    currentStyle = '无';
    updateCurrentStyleDisplay('无');
    updateSelectedStylesDisplay();
    $('styleCategorySelect').value = '';
    $('styleNameSelect').innerHTML = '<option value="">先选择分类</option>';
    $('styleNameSelect').disabled = true;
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

            // 显示优化按钮
            showOptimizationButtons();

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

function openABModal() {
    // 从实际风格按钮中获取风格列表
    const container = $('abStyleSelect');
    const styleButtons = document.querySelectorAll('.style-btn[data-style]');
    const styles = [];

    styleButtons.forEach(btn => {
        const styleName = btn.dataset.style;
        if (styleName && styleName !== '无') {
            styles.push(styleName);
        }
    });

    // 限制显示常用的风格（最多15个）
    const displayStyles = styles.slice(0, 15);

    container.innerHTML = displayStyles.map(style => `
        <label class="ab-style-checkbox">
            <input type="checkbox" value="${escapeHtml(style)}" name="abStyle">
            <span>${escapeHtml(style)}</span>
        </label>
    `).join('');

    // 添加提示文字
    if (styles.length > 15) {
        container.innerHTML += `<p class="form-hint" style="margin-top: 10px;">显示前 15 个风格，共 ${styles.length} 个可选</p>`;
    }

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

                // 视觉反馈
                tag.classList.add('added');
                setTimeout(() => tag.classList.remove('added'), 300);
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
        // Ctrl+B: Open batch
        if (e.ctrlKey && e.key === 'b') {
            e.preventDefault();
            openBatch();
        }
        // Ctrl+S: Open settings (in input areas only, avoid browser save dialog)
        if (e.ctrlKey && e.key === 's') {
            const activeTag = document.activeElement.tagName;
            if (activeTag === 'TEXTAREA' || activeTag === 'INPUT') {
                e.preventDefault();
                openSettings();
            }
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
    initStyleDropdown();
    initQuickTags();
    initSidebar();
    initKeyboardShortcuts();
    initSuggestions();
    initModalBackdrop();
    initModalEscape();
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

    // 新功能按钮
    $('enhancePosBtn').addEventListener('click', enhancePrompt);
    $('smartNegBtn').addEventListener('click', smartNegative);
    $('dualGenerateBtn').addEventListener('click', dualGenerate);
    $('useEnhanced').addEventListener('click', useEnhancedPrompt);

    // 关闭建议区域
    $('closeSuggestions').addEventListener('click', () => {
        $('suggestionsSection').style.display = 'none';
    });

    // Quality level slider
    $('qualityLevel').addEventListener('input', (e) => {
        $('qualityLevelValue').textContent = e.target.value;
    });

    // 延迟初始化风格下拉菜单
    setTimeout(initStyleDropdown, 100);
});

// ==================== Prompt Optimization Features ====================

// 显示优化按钮（生成成功后调用）
function showOptimizationButtons() {
    const enhanceBtn = $('enhancePosBtn');
    const smartNegBtn = $('smartNegBtn');

    // 显示按钮并添加动画
    enhanceBtn.style.display = 'inline-flex';
    smartNegBtn.style.display = 'inline-flex';

    // 使用 requestAnimationFrame 确保动画生效
    requestAnimationFrame(() => {
        enhanceBtn.classList.add('visible');
        smartNegBtn.classList.add('visible');
    });
}

// 1. Prompt 增强器
async function enhancePrompt() {
    const prompt = $('posOutput').value.trim();
    if (!prompt) {
        showStatus('请先生成 Prompt', 'error');
        return;
    }

    $('enhancePosBtn').disabled = true;
    showStatus('正在增强 Prompt...', 'loading');

    try {
        const response = await fetch('/api/enhance', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ prompt: prompt, type: 'general' })
        });

        const data = await response.json();

        if (data.success) {
            $('enhanceSection').style.display = 'block';
            $('enhancedPrompt').value = data.enhanced;

            // 显示变更说明
            const changesHtml = data.changes.map(c => `<li>${escapeHtml(c)}</li>`).join('');
            $('enhanceChanges').innerHTML = `<strong>变更说明：</strong><ul>${changesHtml}</ul>`;

            // 显示使用建议
            if (data.tips && data.tips.length > 0) {
                $('enhanceChanges').innerHTML += `<div class="enhance-tips"><strong>💡 建议：</strong>${data.tips.join('、')}</div>`;
            }

            showStatus('增强完成！', 'success');
        } else {
            showStatus('增强失败：' + data.error, 'error');
        }
    } catch (err) {
        showStatus('增强失败：' + err.message, 'error');
    } finally {
        $('enhancePosBtn').disabled = false;
    }
}

// 使用增强后的 Prompt
function useEnhancedPrompt() {
    $('posOutput').value = $('enhancedPrompt').value;
    $('enhanceSection').style.display = 'none';
    showStatus('已应用增强后的 Prompt', 'success');
}

// 2. Negative Prompt 智能生成
async function smartNegative() {
    const positive = $('posOutput').value.trim();
    if (!positive) {
        showStatus('请先生成 Positive Prompt', 'error');
        return;
    }

    $('smartNegBtn').disabled = true;
    showStatus('正在智能生成 Negative Prompt...', 'loading');

    try {
        const response = await fetch('/api/smart-negative', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ positive: positive, type: 'general' })
        });

        const data = await response.json();

        if (data.success) {
            $('negOutput').value = data.negative;
            showStatus('智能生成完成！', 'success');

            // 显示推理说明（如果有）
            if (data.reasoning && data.reasoning.length > 0) {
                console.log('推理说明：', data.reasoning.join('；'));
            }
        } else {
            showStatus('生成失败：' + data.error, 'error');
        }
    } catch (err) {
        showStatus('生成失败：' + err.message, 'error');
    } finally {
        $('smartNegBtn').disabled = false;
    }
}

// 3. 双版本生成
async function dualGenerate() {
    const posText = $('posInput').value.trim();
    if (!posText) {
        showStatus('请输入描述', 'error');
        return;
    }

    openModal('dualModal');
    $('dualLoading').style.display = 'block';
    $('dualResults').innerHTML = '';
    $('dualProgressText').textContent = '正在生成双版本...';

    try {
        const response = await fetch('/api/dual-generate', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                positive: posText,
                style: currentStyle
            })
        });

        const data = await response.json();

        if (data.success) {
            $('dualLoading').style.display = 'none';

            // 显示两个版本
            $('dualResults').innerHTML = `
                <div class="dual-version">
                    <div class="dual-card">
                        <div class="dual-header">
                            <span class="dual-label">🚀 简洁版</span>
                            <span class="dual-desc">${escapeHtml(data.comparison.a_style)}</span>
                        </div>
                        <textarea class="dual-textarea" readonly>${escapeHtml(data.version_a)}</textarea>
                        <button class="btn btn-primary" onclick="useDualVersion('a', \`${data.version_a.replace(/`/g, '\\`')}\`)">使用此版本</button>
                    </div>
                    <div class="dual-card">
                        <div class="dual-header">
                            <span class="dual-label">🎨 详细版</span>
                            <span class="dual-desc">${escapeHtml(data.comparison.b_style)}</span>
                        </div>
                        <textarea class="dual-textarea" readonly>${escapeHtml(data.version_b)}</textarea>
                        <button class="btn btn-primary" onclick="useDualVersion('b', \`${data.version_b.replace(/`/g, '\\`')}\`)">使用此版本</button>
                    </div>
                </div>
                <div class="dual-recommendation">
                    <strong>💡 推荐：</strong>${escapeHtml(data.comparison.recommendation)}
                </div>
            `;
        } else {
            $('dualProgressText').textContent = '生成失败：' + data.error;
        }
    } catch (err) {
        $('dualProgressText').textContent = '生成失败：' + err.message;
    }
}

function useDualVersion(version, prompt) {
    $('posOutput').value = prompt;
    lastGeneratedChinese = $('posInput').value.trim();
    showOptimizationButtons();
    $('rateBtn').style.display = 'inline-flex';
    closeModal('dualModal');
    showStatus(`已应用${version === 'a' ? '简洁' : '详细'}版本`, 'success');
}

// 5. 实时建议
let suggestTimeout = null;

function initSuggestions() {
    $('posInput').addEventListener('input', (e) => {
        clearTimeout(suggestTimeout);
        const text = e.target.value.trim();

        if (text.length < 5) {
            $('suggestionsSection').style.display = 'none';
            return;
        }

        // 防抖：300ms 后发起请求
        suggestTimeout = setTimeout(() => fetchSuggestions(text), 300);
    });
}

async function fetchSuggestions(text) {
    try {
        const response = await fetch('/api/suggest', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                chinese: text,
                partial: $('posOutput').value.trim()
            })
        });

        const data = await response.json();

        console.log('[Suggestions] API response:', data);

        if (data.success && data.suggestions && data.suggestions.length > 0) {
            renderSuggestions(data);
        } else if (data.success && data.keywords && Object.keys(data.keywords).length > 0) {
            renderSuggestions(data);
        } else {
            $('suggestionsSection').style.display = 'none';
        }
    } catch (err) {
        console.error('[Suggestions] Fetch failed:', err);
        // 静默失败，不影响用户体验
    }
}

function renderSuggestions(data) {
    console.log('[Suggestions] Rendering:', data);

    let html = '';

    // 显示建议方向
    if (data.suggestions && Array.isArray(data.suggestions) && data.suggestions.length > 0) {
        html += '<div class="suggest-directions">';
        data.suggestions.forEach((s, index) => {
            if (!s || !s.direction) return;

            const direction = escapeHtml(s.direction || '');
            const reason = escapeHtml(s.reason || '');
            const example = escapeHtml(s.example || '');

            if (!direction) return;

            html += `<button class="suggest-tag" data-index="${index}" data-example="${example}">
                <span class="suggest-dir">💡 ${direction}</span>
                <span class="suggest-reason">${reason}</span>
                <span class="suggest-example">点击添加：「${example}」</span>
            </button>`;
        });
        html += '</div>';
    }

    // 显示关键词推荐
    if (data.keywords && typeof data.keywords === 'object' && Object.keys(data.keywords).length > 0) {
        html += '<div class="suggest-keywords">';
        for (const [category, words] of Object.entries(data.keywords)) {
            if (!Array.isArray(words)) continue;

            html += `<div class="keyword-group">
                <span class="keyword-category">${escapeHtml(category)}：</span>
                <div class="keyword-list">
                ${words.map((w, i) => `<span class="keyword-tag" data-keyword="${escapeHtml(w)}">${escapeHtml(w)}</span>`).join('')}
                </div>
            </div>`;
        }
        html += '</div>';
    }

    if (html) {
        $('suggestionsContent').innerHTML = html;
        $('suggestionsSection').style.display = 'block';

        // 绑定点击事件
        document.querySelectorAll('.suggest-tag').forEach(btn => {
            btn.addEventListener('click', () => {
                const example = btn.dataset.example;
                if (example) {
                    addToInput(example);
                }
            });
        });

        document.querySelectorAll('.keyword-tag').forEach(tag => {
            tag.addEventListener('click', () => {
                const keyword = tag.dataset.keyword;
                if (keyword) {
                    addToInput(keyword);
                }
            });
        });
    } else {
        $('suggestionsSection').style.display = 'none';
    }
}

function addToInput(text) {
    const input = $('posInput');
    const current = input.value.trim();

    if (!current) {
        input.value = text;
    } else if (!current.includes(text)) {
        input.value = current + '，' + text;
    }

    // 聚焦输入框并移动光标到末尾
    input.focus();
    input.setSelectionRange(input.value.length, input.value.length);

    showStatus(`已添加：「${text}」`, 'success');
}

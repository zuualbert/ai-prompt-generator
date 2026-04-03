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
let compareSelection = [];  // 对比模式选中的历史记录 ID
let currentABMode = 'style';  // A/B 对比模式: 'style' 或 'variant'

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

// ==================== Theme Toggle ====================

const THEMES = ['dark', 'light', 'auto'];
const THEME_ICONS = { dark: '🌙', light: '☀️', auto: '🔄' };
let currentThemeIndex = 0;

function initTheme() {
    // 从 localStorage 读取主题偏好
    const savedTheme = localStorage.getItem('theme') || 'auto';
    currentThemeIndex = THEMES.indexOf(savedTheme);
    applyTheme(savedTheme);
}

function applyTheme(theme) {
    document.documentElement.setAttribute('data-theme', theme);
    updateThemeIcon(theme);
    localStorage.setItem('theme', theme);
}

function updateThemeIcon(theme) {
    $('themeToggle').textContent = THEME_ICONS[theme];
    $('themeToggle').title = `当前主题: ${theme === 'dark' ? '深色' : theme === 'light' ? '浅色' : '自动'}`;
}

function toggleTheme() {
    currentThemeIndex = (currentThemeIndex + 1) % THEMES.length;
    applyTheme(THEMES[currentThemeIndex]);
    showStatus(`主题切换为: ${THEMES[currentThemeIndex] === 'dark' ? '深色' : THEMES[currentThemeIndex] === 'light' ? '浅色' : '自动'}`, 'success');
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

            // 显示检测到的语言
            if (data.language) {
                displayDetectedLanguage(data.language);
            }

            // 添加成功动画
            $('generateBtn').classList.add('success');
            setTimeout(() => $('generateBtn').classList.remove('success'), 500);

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
        const days = $('historyTimeFilter').value;

        let url = '/api/history?filter=' + filter;
        if (query) url += '&q=' + encodeURIComponent(query);
        if (days) url += '&days=' + days;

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
        const isSelected = compareSelection.includes(item.id);
        div.className = 'history-item' + (isSelected ? ' selected-for-compare' : '');
        div.dataset.id = item.id;

        // 显示名称：优先用户命名，否则显示中文描述（截断）
        const displayName = item.name || truncateText(item.input_zh, 30);
        const timeStr = formatTime(item.timestamp);

        div.innerHTML = `
            <div class="history-item-compact" onclick="toggleHistoryExpand('${item.id}')">
                <div class="history-item-main">
                    <span class="history-item-star">${item.is_favorite ? '⭐' : ''}</span>
                    <span class="history-item-title">${escapeHtml(displayName)}</span>
                    <span class="history-item-time">${timeStr}</span>
                </div>
                <div class="history-item-quick-actions">
                    <button class="btn-quick" onclick="event.stopPropagation(); reuseHistory('${item.id}')" title="重用">📋</button>
                    <button class="btn-quick btn-delete" onclick="event.stopPropagation(); deleteHistory('${item.id}')" title="删除">×</button>
                </div>
            </div>
            <div class="history-item-expand" id="expand-${item.id}">
                <div class="history-detail-section">
                    <div class="history-detail-label">📝 中文描述</div>
                    <div class="history-detail-content">${escapeHtml(item.input_zh)}</div>
                </div>
                <div class="history-detail-section">
                    <div class="history-detail-label">✅ Positive Prompt</div>
                    <div class="history-detail-content prompt-text">${escapeHtml(item.output_en)}</div>
                    <button class="btn-copy-small" onclick="copyToClipboard(\`${escapeHtml(item.output_en.replace(/`/g, '\\`'))}\`)" title="复制">📋</button>
                </div>
                ${item.negative ? `
                <div class="history-detail-section">
                    <div class="history-detail-label">❌ Negative Prompt</div>
                    <div class="history-detail-content prompt-text">${escapeHtml(item.negative)}</div>
                    <button class="btn-copy-small" onclick="copyToClipboard(\`${escapeHtml(item.negative.replace(/`/g, '\\`'))}\`)" title="复制">📋</button>
                </div>
                ` : ''}
                <div class="history-detail-actions">
                    <button class="btn btn-sm" onclick="reuseHistory('${item.id}')">📋 重用</button>
                    <button class="btn btn-sm" onclick="openInpaintFromHistory('${item.id}')">🔧 修复</button>
                    <button class="btn btn-sm" onclick="showRenameModal('${item.id}', '${escapeHtml(item.name || '')}')">✏️ 重命名</button>
                    <button class="btn btn-sm" onclick="toggleFavorite('${item.id}')">${item.is_favorite ? '☆ 取消收藏' : '⭐ 收藏'}</button>
                </div>
                ${(item.tags && item.tags.length > 0) ? `
                <div class="history-tags">
                    ${item.tags.map(tag => `
                        <span class="tag-badge">
                            ${escapeHtml(tag)}
                            <button class="tag-remove" onclick="removeTag('${item.id}', '${escapeHtml(tag)}')">×</button>
                        </span>
                    `).join('')}
                    <button class="tag-add-btn" onclick="showAddTagModal('${item.id}')">+</button>
                </div>
                ` : `
                <div class="history-tags">
                    <button class="tag-add-btn" onclick="showAddTagModal('${item.id}')">+ 添加标签</button>
                </div>
                `}
            </div>
        `;
        container.appendChild(div);
    });
}

function truncateText(text, maxLen) {
    if (!text) return '';
    return text.length > maxLen ? text.substring(0, maxLen) + '...' : text;
}

function toggleHistoryExpand(id) {
    const expandEl = $(`expand-${id}`);
    if (expandEl) {
        expandEl.classList.toggle('show');
    }
}

function reuseHistory(id) {
    fetch('/api/history')
        .then(r => r.json())
        .then(items => {
            const item = items.find(i => i.id === id);
            if (item) {
                $('posInput').value = item.input_zh;
                $('posOutput').value = item.output_en;
                $('negOutput').value = item.negative || '';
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

// ==================== Rename History ====================
let currentRenameId = null;

function showRenameModal(id, currentName) {
    currentRenameId = id;
    $('renameInput').value = currentName || '';
    $('renameModal').classList.add('show');
    $('renameInput').focus();
    $('renameInput').select();
}

function closeRenameModal() {
    $('renameModal').classList.remove('show');
    currentRenameId = null;
}

async function saveRename() {
    if (!currentRenameId) return;

    const name = $('renameInput').value.trim();

    try {
        const response = await fetch(`/api/history/${currentRenameId}/rename`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ name: name })
        });

        const data = await response.json();

        if (data.success) {
            loadHistory();
            showStatus(name ? '已重命名' : '已清除名称', 'success');
        } else {
            showStatus('重命名失败：' + data.error, 'error');
        }
    } catch (err) {
        console.error('Failed to rename:', err);
        showStatus('重命名失败', 'error');
    }

    closeRenameModal();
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

// ==================== Tag Management ====================
let currentTagItemId = null;

function showAddTagModal(itemId) {
    currentTagItemId = itemId;
    $('addTagInput').value = '';
    $('addTagModal').classList.add('show');
    $('addTagInput').focus();
}

function closeAddTagModal() {
    $('addTagModal').classList.remove('show');
    currentTagItemId = null;
}

async function addTag() {
    const tag = $('addTagInput').value.trim();
    if (!tag) {
        showStatus('请输入标签名称', 'error');
        return;
    }

    try {
        const response = await fetch(`/api/history/${currentTagItemId}/tags`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ tag })
        });

        const result = await response.json();
        if (result.success) {
            closeAddTagModal();
            loadHistory();
            showStatus('标签已添加', 'success');
        } else {
            showStatus(result.error || '添加标签失败', 'error');
        }
    } catch (err) {
        console.error('Failed to add tag:', err);
        showStatus('添加标签失败', 'error');
    }
}

async function removeTag(itemId, tag) {
    try {
        const response = await fetch(`/api/history/${itemId}/tags/${encodeURIComponent(tag)}`, {
            method: 'DELETE'
        });

        const result = await response.json();
        if (result.success) {
            loadHistory();
            showStatus('标签已移除', 'success');
        } else {
            showStatus(result.error || '移除标签失败', 'error');
        }
    } catch (err) {
        console.error('Failed to remove tag:', err);
        showStatus('移除标签失败', 'error');
    }
}

async function searchByTag(tag) {
    try {
        const response = await fetch('/api/history/search/tags', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ tags: [tag] })
        });

        const result = await response.json();
        if (result.success) {
            renderHistory(result.items);
            $('historyCount').textContent = `按标签 "${tag}" 搜索到 ${result.count} 条`;
            // 高亮选中的标签
            highlightSidebarTag(tag);
        }
    } catch (err) {
        console.error('Failed to search by tag:', err);
        showStatus('搜索失败', 'error');
    }
}

let currentActiveTag = null;

async function loadSidebarTags() {
    try {
        const response = await fetch('/api/history/tags');
        const result = await response.json();
        if (result.success) {
            renderSidebarTags(result.tags);
        }
    } catch (err) {
        console.error('Failed to load tags:', err);
    }
}

function renderSidebarTags(tags) {
    const container = $('sidebarTagsList');
    container.innerHTML = '';

    if (tags.length === 0) {
        container.innerHTML = '<span class="no-tags-hint">暂无标签</span>';
        return;
    }

    tags.forEach(tag => {
        const span = document.createElement('span');
        span.className = 'sidebar-tag-item';
        span.textContent = tag;
        span.onclick = () => {
            if (currentActiveTag === tag) {
                // 取消选中，显示全部
                clearTagFilter();
            } else {
                searchByTag(tag);
            }
        };
        container.appendChild(span);
    });
}

function highlightSidebarTag(tag) {
    // 移除之前的激活状态
    const items = $('sidebarTagsList').querySelectorAll('.sidebar-tag-item');
    items.forEach(item => item.classList.remove('active'));

    // 添加新的激活状态
    const targetItem = Array.from(items).find(item => item.textContent === tag);
    if (targetItem) {
        targetItem.classList.add('active');
        currentActiveTag = tag;
    }
}

function clearTagFilter() {
    currentActiveTag = null;
    const items = $('sidebarTagsList').querySelectorAll('.sidebar-tag-item');
    items.forEach(item => item.classList.remove('active'));
    loadHistory();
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

    // Render shortcuts list
    renderShortcutsList();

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
    // Initialize style dropdowns
    initBatchStyleDropdown();
    // Restore last selected style from localStorage
    const lastStyle = localStorage.getItem('batchLastStyle') || '无';
    setBatchStyle(lastStyle);
    updateBatchLineCount();
    $('batchModal').classList.add('show');
}

let batchStyleData = {};
let batchCurrentStyle = '无';

function initBatchStyleDropdown() {
    const categorySelect = $('batchStyleCategory');
    const nameSelect = $('batchStyleName');

    // Build style data from existing stylesData
    const categories = {};
    stylesData.forEach(s => {
        const cat = s.category || '其他';
        if (!categories[cat]) categories[cat] = [];
        categories[cat].push(s);
    });

    batchStyleData = categories;

    // Populate category dropdown
    categorySelect.innerHTML = '<option value="">选择分类...</option>';
    Object.keys(categories).sort().forEach(cat => {
        const opt = document.createElement('option');
        opt.value = cat;
        opt.textContent = cat + ' (' + categories[cat].length + ')';
        categorySelect.appendChild(opt);
    });
}

function onBatchStyleCategoryChange() {
    const category = $('batchStyleCategory').value;
    const nameSelect = $('batchStyleName');

    if (!category) {
        nameSelect.disabled = true;
        nameSelect.innerHTML = '<option value="">先选择分类</option>';
        return;
    }

    const styles = batchStyleData[category] || [];
    nameSelect.disabled = false;
    nameSelect.innerHTML = '<option value="">选择风格...</option>';
    styles.forEach(s => {
        const opt = document.createElement('option');
        opt.value = s.name;
        opt.textContent = s.name;
        if (s.description) opt.title = s.description;
        nameSelect.appendChild(opt);
    });
}

function onBatchStyleNameChange() {
    batchCurrentStyle = $('batchStyleName').value || '无';
    $('batchCurrentStyle').textContent = batchCurrentStyle;
    localStorage.setItem('batchLastStyle', batchCurrentStyle);
}

function setBatchStyle(styleName) {
    // Find the category for this style
    for (const [cat, styles] of Object.entries(batchStyleData)) {
        const found = styles.find(s => s.name === styleName);
        if (found) {
            $('batchStyleCategory').value = cat;
            onBatchStyleCategoryChange();
            $('batchStyleName').value = styleName;
            onBatchStyleNameChange();
            return;
        }
    }
    // Default to "无"
    batchCurrentStyle = '无';
    $('batchCurrentStyle').textContent = '无';
}

function addBatchExample(text) {
    const input = $('batchInput');
    const currentText = input.value.trim();
    input.value = currentText ? currentText + '\n' + text : text;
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
        showStatus('请输入要生成的内容', 'error');
        return;
    }

    const lines = text.split('\n').filter(line => line.trim());
    const style = batchCurrentStyle;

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

let batchResults = [];  // Store batch results for export

function handleBatchEvent(data) {
    if (data.type === 'start') {
        batchResults = [];
        $('progressText').textContent = `开始生成 ${data.total} 条...`;
        $('batchResultsHeader').style.display = 'none';
    } else if (data.type === 'progress') {
        // 更新进度条
        const percent = Math.round((data.index / data.total) * 100);
        $('progressFill').style.width = percent + '%';
        $('progressText').textContent = `进度: ${data.index}/${data.total} (${data.successCount} 成功, ${data.failCount} 失败)`;

        // Store result
        batchResults.push({
            index: data.index,
            input: data.input,
            output: data.output,
            success: data.success,
            error: data.error
        });

        // 添加结果项
        const container = $('resultsList');
        const div = document.createElement('div');
        div.className = `result-item ${data.success ? 'success' : 'error'}`;
        div.dataset.index = data.index - 1;
        div.innerHTML = `
            <input type="checkbox" class="batch-result-checkbox" data-index="${data.index - 1}" ${data.success ? 'checked' : ''}>
            <span class="result-icon">${data.success ? '✅' : '❌'}</span>
            <span class="result-input">${escapeHtml(data.input)}${data.success ? ' → ' + escapeHtml(data.output.substring(0, 60)) + (data.output.length > 60 ? '...' : '') : ' → ' + escapeHtml(data.error || '失败')}</span>
            ${data.success ? `<button class="btn btn-ghost btn-sm" onclick="copyToClipboard(decodeURIComponent('${encodeURIComponent(data.output)}'))">📋</button>` : ''}
        `;
        container.appendChild(div);

        // 滚动到最新
        container.scrollTop = container.scrollHeight;

    } else if (data.type === 'complete') {
        $('progressText').textContent = `✅ 完成！${data.successCount}/${data.total} 成功`;
        $('batchResultsHeader').style.display = 'flex';
        showStatus(`批量生成完成：${data.successCount} 成功，${data.failCount} 失败`, 'success');

    } else if (data.type === 'error') {
        $('progressText').textContent = '❌ 错误：' + data.message;
        showStatus('生成失败：' + data.message, 'error');
    }
}

function toggleSelectAllBatch() {
    const checked = $('selectAllBatch').checked;
    document.querySelectorAll('.batch-result-checkbox').forEach(cb => {
        cb.checked = checked;
    });
}

function copySelectedBatch() {
    const selected = getSelectedBatchResults();
    if (selected.length === 0) {
        showStatus('请先选择要复制的结果', 'warning');
        return;
    }
    const text = selected.map(r => r.output).join('\n\n---\n\n');
    copyToClipboard(text);
    showStatus(`已复制 ${selected.length} 条结果`, 'success');
}

function getSelectedBatchResults() {
    const selected = [];
    document.querySelectorAll('.batch-result-checkbox:checked').forEach(cb => {
        const index = parseInt(cb.dataset.index);
        if (batchResults[index] && batchResults[index].success) {
            selected.push(batchResults[index]);
        }
    });
    return selected;
}

function exportBatchJSON() {
    const selected = getSelectedBatchResults();
    if (selected.length === 0) {
        showStatus('请先选择要导出的结果', 'warning');
        return;
    }
    const data = {
        exportTime: new Date().toISOString(),
        style: batchCurrentStyle,
        count: selected.length,
        results: selected.map(r => ({
            input: r.input,
            output: r.output
        }))
    };
    downloadFile(JSON.stringify(data, null, 2), 'batch-results.json', 'application/json');
    showStatus(`已导出 ${selected.length} 条结果 (JSON)`, 'success');
}

function exportBatchTXT() {
    const selected = getSelectedBatchResults();
    if (selected.length === 0) {
        showStatus('请先选择要导出的结果', 'warning');
        return;
    }
    const lines = selected.map(r => `【中文】${r.input}\n【英文】${r.output}`);
    downloadFile(lines.join('\n\n' + '='.repeat(40) + '\n\n'), 'batch-results.txt', 'text/plain');
    showStatus(`已导出 ${selected.length} 条结果 (TXT)`, 'success');
}

function downloadFile(content, filename, mimeType) {
    const blob = new Blob([content], { type: mimeType });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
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

function switchABMode(mode) {
    currentABMode = mode;

    // 更新按钮状态
    document.querySelectorAll('.ab-mode-btn').forEach(btn => {
        btn.classList.toggle('active', btn.dataset.mode === mode);
    });

    // 显示/隐藏对应内容
    $('abStyleMode').style.display = mode === 'style' ? 'block' : 'none';
    $('abVariantMode').style.display = mode === 'variant' ? 'block' : 'none';

    // 清空结果
    $('abResults').innerHTML = '';
}

function openABModal() {
    // 重置为风格对比模式
    currentABMode = 'style';
    switchABMode('style');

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

    // 设置当前风格（用于变体模式）
    $('abCurrentStyle').textContent = currentStyle;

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

    $('startAB').disabled = true;
    $('startAB').textContent = '生成中...';
    $('abLoading').style.display = 'block';
    $('abProgressFill').style.width = '0%';
    $('abResults').innerHTML = '';

    try {
        if (currentABMode === 'variant') {
            // 变体模式
            await startVariantCompare(posText);
        } else {
            // 风格对比模式
            await startStyleCompare(posText);
        }
        $('abProgressText').textContent = '✅ 对比生成完成！';

    } catch (err) {
        showStatus('生成失败：' + err.message, 'error');
    } finally {
        $('startAB').disabled = false;
        $('startAB').textContent = '🔄 开始对比';
    }
}

async function startStyleCompare(posText) {
    // 获取选中的风格
    const checkedStyles = [];
    document.querySelectorAll('input[name="abStyle"]:checked').forEach(cb => {
        checkedStyles.push(cb.value);
    });

    if (checkedStyles.length < 2) {
        showStatus('请至少选择 2 个风格进行对比', 'error');
        $('startAB').disabled = false;
        $('startAB').textContent = '🔄 开始对比';
        return;
    }

    if (checkedStyles.length > 3) {
        showStatus('最多选择 3 个风格进行对比', 'error');
        $('startAB').disabled = false;
        $('startAB').textContent = '🔄 开始对比';
        return;
    }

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

    renderABResults(results, posText);
}

async function startVariantCompare(posText) {
    // 获取选中的变体类型
    const variantTypes = [];
    document.querySelectorAll('input[name="variantType"]:checked').forEach(cb => {
        variantTypes.push(cb.value);
    });

    if (variantTypes.length < 1) {
        showStatus('请至少选择 1 种变体类型', 'error');
        $('startAB').disabled = false;
        $('startAB').textContent = '🔄 开始对比';
        return;
    }

    $('abProgressText').textContent = '正在生成变体...';
    $('abProgressFill').style.width = '50%';

    const response = await fetch('/api/variants', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
            positive: posText,
            style: currentStyle,
            variant_types: variantTypes
        })
    });

    $('abProgressFill').style.width = '100%';

    const data = await response.json();
    if (data.success) {
        // 转换变体结果为 AB 结果格式
        const results = data.variants.map(v => ({
            style: v.type === 'concise' ? '简洁版' : (v.type === 'detailed' ? '详细版' : '创意版'),
            prompt: v.prompt,
            description: v.description
        }));
        renderVariantResults(results, posText, data.comparison);
    } else {
        showStatus('生成失败：' + data.error, 'error');
    }
}

function renderVariantResults(results, originalText, comparison) {
    const container = $('abResults');
    container.innerHTML = `
        <p class="form-hint" style="margin-bottom: 12px;">${escapeHtml(comparison)}</p>
        ${results.map((r, index) => `
            <div class="ab-result-card">
                <div class="ab-result-header">
                    <span class="ab-result-style">${escapeHtml(r.style)}</span>
                    <div class="ab-result-actions">
                        ${r.prompt ? `<button class="btn btn-sm" onclick="useABResult('${escapeHtml(r.style)}', \`${r.prompt.replace(/`/g, '\\`')}\`)">使用</button>` : ''}
                        ${r.prompt ? `<button class="btn btn-sm" onclick="copyToClipboard(\`${r.prompt.replace(/`/g, '\\`')}\`)">📋</button>` : ''}
                    </div>
                </div>
                <div class="ab-result-content">
                    ${r.description ? `<p class="form-hint" style="margin-bottom: 8px;">${escapeHtml(r.description)}</p>` : ''}
                    ${r.prompt ? escapeHtml(r.prompt) : '<span style="color: var(--danger-color);">生成失败</span>'}
                </div>
            </div>
        `).join('')}
    `;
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
// Default shortcuts configuration
const DEFAULT_SHORTCUTS = {
    generate: { key: 'Enter', ctrl: true, shift: false, alt: false, action: 'generate', label: '生成 Prompt' },
    toggleSidebar: { key: 'h', ctrl: true, shift: false, alt: false, action: 'toggleSidebar', label: '切换历史记录' },
    openBatch: { key: 'b', ctrl: true, shift: false, alt: false, action: 'openBatch', label: '批量生成' },
    openSettings: { key: 's', ctrl: true, shift: false, alt: false, action: 'openSettings', label: '打开设置' },
    copyPositive: { key: 'C', ctrl: true, shift: true, alt: false, action: 'copyPositive', label: '复制 Positive Prompt' },
    escape: { key: 'Escape', ctrl: false, shift: false, alt: false, action: 'closeModal', label: '关闭弹窗' }
};

// Load shortcuts from localStorage or use defaults
let shortcutsConfig = JSON.parse(localStorage.getItem('shortcutsConfig')) || DEFAULT_SHORTCUTS;

function getShortcutDisplay(shortcut) {
    const parts = [];
    if (shortcut.ctrl) parts.push('Ctrl');
    if (shortcut.shift) parts.push('Shift');
    if (shortcut.alt) parts.push('Alt');
    parts.push(shortcut.key === 'Enter' ? 'Enter' : shortcut.key.toUpperCase());
    return parts.join(' + ');
}

function matchesShortcut(e, shortcut) {
    return e.key === shortcut.key &&
           e.ctrlKey === shortcut.ctrl &&
           e.shiftKey === shortcut.shift &&
           e.altKey === shortcut.alt;
}

function executeShortcutAction(action) {
    switch (action) {
        case 'generate':
            generatePrompt();
            break;
        case 'toggleSidebar':
            $('sidebar').classList.toggle('collapsed');
            break;
        case 'openBatch':
            openBatch();
            break;
        case 'openSettings':
            openSettings();
            break;
        case 'copyPositive':
            const posOutput = $('posOutput');
            if (posOutput && posOutput.value) {
                copyToClipboard(posOutput.value);
                showStatus('已复制 Positive Prompt', 'success');
            } else {
                showStatus('没有可复制的 Prompt', 'warning');
            }
            break;
        case 'closeModal':
            const openModal = document.querySelector('.modal.show');
            if (openModal) {
                openModal.classList.remove('show');
            }
            break;
    }
}

function initKeyboardShortcuts() {
    document.addEventListener('keydown', (e) => {
        // Check all shortcuts from config
        for (const [name, shortcut] of Object.entries(shortcutsConfig)) {
            if (matchesShortcut(e, shortcut)) {
                // For openSettings, only trigger in input areas to avoid browser save dialog
                if (shortcut.action === 'openSettings') {
                    const activeTag = document.activeElement.tagName;
                    if (activeTag !== 'TEXTAREA' && activeTag !== 'INPUT') {
                        continue;
                    }
                }
                e.preventDefault();
                executeShortcutAction(shortcut.action);
                return;
            }
        }
    });
}

function resetShortcutsToDefault() {
    shortcutsConfig = { ...DEFAULT_SHORTCUTS };
    localStorage.setItem('shortcutsConfig', JSON.stringify(shortcutsConfig));
    renderShortcutsList();
    showStatus('快捷键已恢复默认', 'success');
}

function renderShortcutsList() {
    const container = $('shortcutsList');
    if (!container) return;

    container.innerHTML = '';
    for (const [name, shortcut] of Object.entries(shortcutsConfig)) {
        const item = document.createElement('div');
        item.className = 'shortcut-item';
        item.dataset.name = name;

        const display = getShortcutDisplay(shortcut);
        item.innerHTML = `
            <span class="shortcut-keys"><kbd>${display.replace(/ \+ /g, '</kbd> + <kbd>')}</kbd></span>
            <span class="shortcut-label">${shortcut.label}</span>
            <button class="btn btn-ghost btn-sm shortcut-edit" onclick="startEditShortcut('${name}')">✏️</button>
        `;
        container.appendChild(item);
    }
}

let editingShortcut = null;
let editListener = null;

function startEditShortcut(name) {
    editingShortcut = name;
    const item = document.querySelector(`.shortcut-item[data-name="${name}"]`);
    if (!item) return;

    // Show editing state
    item.classList.add('editing');
    const keysSpan = item.querySelector('.shortcut-keys');
    keysSpan.innerHTML = '<kbd class="recording">按下新快捷键...</kbd>';

    // Disable other edit buttons
    document.querySelectorAll('.shortcut-edit').forEach(btn => {
        btn.disabled = btn.closest('.shortcut-item') !== item;
    });

    // Add temporary keydown listener for recording
    editListener = (e) => {
        e.preventDefault();
        e.stopPropagation();

        // Escape cancels editing
        if (e.key === 'Escape') {
            cancelEditShortcut();
            return;
        }

        // Only accept valid keys (letters, numbers, Enter, function keys)
        const validKeys = /^[a-zA-Z0-9]$|^Enter$|^F[0-9]+$|^Arrow/;
        if (!validKeys.test(e.key) && e.key !== 'Escape') {
            return;
        }

        // Check for conflicts
        const newShortcut = {
            key: e.key,
            ctrl: e.ctrlKey,
            shift: e.shiftKey,
            alt: e.altKey,
            action: shortcutsConfig[name].action,
            label: shortcutsConfig[name].label
        };

        // Check if this shortcut already exists
        for (const [otherName, other] of Object.entries(shortcutsConfig)) {
            if (otherName !== name && matchesShortcut(e, other)) {
                showStatus(`快捷键冲突：已用于 "${other.label}"`, 'error');
                return;
            }
        }

        // Save new shortcut
        shortcutsConfig[name] = newShortcut;
        localStorage.setItem('shortcutsConfig', JSON.stringify(shortcutsConfig));

        // Finish editing
        finishEditShortcut();
        showStatus(`快捷键已更新：${getShortcutDisplay(newShortcut)}`, 'success');
    };

    document.addEventListener('keydown', editListener, true);
}

function cancelEditShortcut() {
    if (editListener) {
        document.removeEventListener('keydown', editListener, true);
        editListener = null;
    }
    editingShortcut = null;
    renderShortcutsList();
    document.querySelectorAll('.shortcut-edit').forEach(btn => btn.disabled = false);
}

function finishEditShortcut() {
    if (editListener) {
        document.removeEventListener('keydown', editListener, true);
        editListener = null;
    }
    editingShortcut = null;
    renderShortcutsList();
    document.querySelectorAll('.shortcut-edit').forEach(btn => btn.disabled = false);
}

// ==================== Helper Functions ====================
// All helper functions are now in Utils module (utils.js)

// ==================== Prompt Compare Mode ====================
function toggleCompareSelection(id) {
    const index = compareSelection.indexOf(id);
    if (index > -1) {
        compareSelection.splice(index, 1);
    } else {
        if (compareSelection.length >= 3) {
            showStatus('最多选择 3 条进行对比', 'warning');
            // 取消勾选
            const checkbox = document.querySelector(`.compare-checkbox[data-id="${id}"]`);
            if (checkbox) checkbox.checked = false;
            return;
        }
        compareSelection.push(id);
    }
    updateCompareButton();
    // 更新卡片样式
    const item = document.querySelector(`.history-item[data-id="${id}"]`);
    if (item) {
        item.classList.toggle('selected-for-compare', compareSelection.includes(id));
    }
}

function updateCompareButton() {
    const btn = $('startCompare');
    const countSpan = $('compareCount');
    if (compareSelection.length >= 2) {
        btn.style.display = 'inline-flex';
        countSpan.textContent = compareSelection.length;
    } else {
        btn.style.display = 'none';
    }
}

function clearCompareSelection() {
    compareSelection = [];
    document.querySelectorAll('.compare-checkbox').forEach(cb => cb.checked = false);
    document.querySelectorAll('.history-item').forEach(item => {
        item.classList.remove('selected-for-compare');
    });
    updateCompareButton();
    closeModal('compareModal');
}

async function openCompareModal() {
    if (compareSelection.length < 2) {
        showStatus('请至少选择 2 条记录进行对比', 'error');
        return;
    }

    // 获取历史数据
    try {
        const response = await fetch('/api/history');
        const items = await response.json();
        const selectedItems = items.filter(i => compareSelection.includes(i.id));

        if (selectedItems.length < 2) {
            showStatus('无法获取选中的记录', 'error');
            return;
        }

        renderCompareResults(selectedItems);
        openModal('compareModal');
    } catch (err) {
        showStatus('加载失败：' + err.message, 'error');
    }
}

function renderCompareResults(items) {
    const container = $('compareResults');
    const showDiff = $('showDiff').checked;

    // 如果启用 diff，计算差异
    if (showDiff && items.length === 2) {
        const diff1 = computeDiff(items[0].output_en, items[1].output_en, 'left');
        const diff2 = computeDiff(items[1].output_en, items[0].output_en, 'right');

        container.innerHTML = items.map((item, index) => `
            <div class="compare-card">
                <div class="compare-card-header">
                    <span class="compare-card-num">#${index + 1}</span>
                    <span class="compare-card-style">${escapeHtml(item.style || '无风格')}</span>
                    <div class="compare-card-actions">
                        <button class="btn btn-sm" onclick="copyToClipboard(\`${item.output_en.replace(/`/g, '\\`')}\`)">📋</button>
                        <button class="btn btn-sm" onclick="useCompareResult('${item.id}')">使用</button>
                    </div>
                </div>
                <div class="compare-card-input">
                    <span class="compare-label">中文描述：</span>
                    ${escapeHtml(item.input_zh)}
                </div>
                <div class="compare-card-output diff-highlight">
                    <span class="compare-label">英文 Prompt：</span>
                    ${index === 0 ? diff1 : diff2}
                </div>
                <div class="compare-card-meta">
                    ${formatTime(item.timestamp)}
                </div>
            </div>
        `).join('');
    } else {
        // 不显示 diff，或超过 2 条记录
        container.innerHTML = items.map((item, index) => `
            <div class="compare-card">
                <div class="compare-card-header">
                    <span class="compare-card-num">#${index + 1}</span>
                    <span class="compare-card-style">${escapeHtml(item.style || '无风格')}</span>
                    <div class="compare-card-actions">
                        <button class="btn btn-sm" onclick="copyToClipboard(\`${item.output_en.replace(/`/g, '\\`')}\`)">📋</button>
                        <button class="btn btn-sm" onclick="useCompareResult('${item.id}')">使用</button>
                    </div>
                </div>
                <div class="compare-card-input">
                    <span class="compare-label">中文描述：</span>
                    ${escapeHtml(item.input_zh)}
                </div>
                <div class="compare-card-output">
                    <span class="compare-label">英文 Prompt：</span>
                    ${escapeHtml(item.output_en)}
                </div>
                <div class="compare-card-meta">
                    ${formatTime(item.timestamp)}
                </div>
            </div>
        `).join('');
    }
}

// Diff 算法：对比两个文本，高亮差异部分
function computeDiff(text1, text2, side) {
    // 按单词分割（保留逗号分隔）
    const words1 = text1.split(/,\s*/);
    const words2 = text2.split(/,\s*/);

    // 创建单词集合用于快速查找
    const set2 = new Set(words2.map(w => w.toLowerCase().trim()));

    // 高亮处理
    const result = words1.map(word => {
        const normalized = word.toLowerCase().trim();
        if (!set2.has(normalized)) {
            // 这个词在另一边不存在，高亮为差异
            return `<span class="diff-${side}">${escapeHtml(word)}</span>`;
        }
        return escapeHtml(word);
    });

    return result.join(', ');
}

function useCompareResult(id) {
    fetch('/api/history')
        .then(r => r.json())
        .then(items => {
            const item = items.find(i => i.id === id);
            if (item) {
                $('posInput').value = item.input_zh;
                $('posOutput').value = item.output_en;
                closeModal('compareModal');
                showStatus('已应用选中的 Prompt', 'success');
            }
        });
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
    $('historyTimeFilter').addEventListener('change', loadHistory);
    document.querySelectorAll('input[name="filter"]').forEach(radio => {
        radio.addEventListener('change', loadHistory);
    });

    $('clearHistory').addEventListener('click', clearHistory);

    // 对比模式按钮
    $('startCompare').addEventListener('click', openCompareModal);
    $('showDiff').addEventListener('change', () => {
        // 重新渲染对比结果
        fetch('/api/history')
            .then(r => r.json())
            .then(items => {
                const selectedItems = items.filter(i => compareSelection.includes(i.id));
                if (selectedItems.length >= 2) {
                    renderCompareResults(selectedItems);
                }
            });
    });
}

// ==================== Initialize ====================
document.addEventListener('DOMContentLoaded', () => {
    initTheme(); // 初始化主题
    initStyleDropdown();
    initQuickTags();
    initSidebar();
    initKeyboardShortcuts();
    initSuggestions();
    initModalBackdrop();
    initModalEscape();
    loadHistory();
    loadSidebarTags(); // 加载标签列表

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
    $('themeToggle').addEventListener('click', toggleTheme); // 主题切换

    // 标签相关
    $('refreshTags').addEventListener('click', loadSidebarTags);

    // 新功能按钮
    $('enhancePosBtn').addEventListener('click', enhancePrompt);
    $('smartNegBtn').addEventListener('click', smartNegative);
    $('dualGenerateBtn').addEventListener('click', dualGenerate);
    $('useEnhanced').addEventListener('click', useEnhancedPrompt);

    // 分层功能按钮
    $('classifyBtn').addEventListener('click', classifyPrompt);
    $('optimizeBtn').addEventListener('click', optimizeLayers);
    $('combineLayersBtn').addEventListener('click', combineLayers);
    $('closeLayer').addEventListener('click', () => {
        $('layerSection').style.display = 'none';
    });

    // 导出按钮
    $('exportBtn').addEventListener('click', openExportModal);
    $('exportJSON').addEventListener('click', exportAsJSON);
    $('exportTXT').addEventListener('click', exportAsTXT);
    $('copyJSONBtn').addEventListener('click', copyJSONToClipboard);
    $('copyTXTBtn').addEventListener('click', copyTXTToClipboard);
    $('copyAllBtn').addEventListener('click', copyAllToClipboard);

    // Inpainting 修复助手
    $('openInpaint').addEventListener('click', openInpaintModal);
    $('inpaintFromOutputBtn').addEventListener('click', openInpaintFromOutput);

    // 关闭建议区域
    $('closeSuggestions').addEventListener('click', () => {
        $('suggestionsSection').style.display = 'none';
    });

    // Quality level slider
    $('qualityLevel').addEventListener('input', (e) => {
        $('qualityLevelValue').textContent = e.target.value;
    });

    // 添加标签输入框 Enter 键
    $('addTagInput').addEventListener('keydown', (e) => {
        if (e.key === 'Enter') {
            addTag();
        }
    });

    // 重命名输入框 Enter 键
    $('renameInput').addEventListener('keydown', (e) => {
        if (e.key === 'Enter') {
            saveRename();
        }
    });

    // 延迟初始化风格下拉菜单
    setTimeout(initStyleDropdown, 100);
});

// ==================== Language Detection ====================
function displayDetectedLanguage(langInfo) {
    const langSection = $('languageSection');
    const langBadge = $('languageBadge');
    const langHint = $('languageHint');

    if (!langSection) return;

    const { code, name, confidence } = langInfo;

    // 设置语言徽章
    langBadge.textContent = name;
    langBadge.className = 'lang-badge lang-' + code;

    // 设置提示信息
    if (code === 'en') {
        langHint.textContent = '英文输入已优化为标准 prompt';
    } else if (code === 'ja') {
        langHint.textContent = '日文输入已转换为英文 prompt';
    } else if (code === 'zh') {
        langHint.textContent = '中文输入已转换为英文 prompt';
    } else if (code === 'mixed') {
        langHint.textContent = '混合语言输入已智能处理';
    } else {
        langHint.textContent = '已生成 prompt';
    }

    // 显示语言检测区域
    langSection.style.display = 'flex';

    // 添加动画
    requestAnimationFrame(() => {
        langSection.classList.add('visible');
    });
}

async function detectLanguageRealtime(text) {
    // 实时语言检测（用于输入框提示）
    if (!text || text.length < 3) {
        const hintEl = $('languageHint');
        if (hintEl) hintEl.textContent = '';
        return;
    }

    try {
        const response = await fetch('/api/detect-language', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ text })
        });

        const data = await response.json();
        if (data.success && data.language) {
            const hintEl = $('languageHint');
            if (hintEl) {
                hintEl.textContent = `检测到 ${data.language.name} (${Math.round(data.language.confidence * 100)}%)`;
            }
        }
    } catch (err) {
        // 静默失败，不影响用户体验
        console.log('Language detection skipped');
    }
}

// ==================== Prompt Optimization Features ====================

// 显示优化按钮（生成成功后调用）
function showOptimizationButtons() {
    const enhanceBtn = $('enhancePosBtn');
    const smartNegBtn = $('smartNegBtn');
    const inpaintBtn = $('inpaintFromOutputBtn');

    // 显示按钮并添加动画
    enhanceBtn.style.display = 'inline-flex';
    smartNegBtn.style.display = 'inline-flex';
    inpaintBtn.style.display = 'inline-flex';

    // 使用 requestAnimationFrame 确保动画生效
    requestAnimationFrame(() => {
        enhanceBtn.classList.add('visible');
        smartNegBtn.classList.add('visible');
        inpaintBtn.classList.add('visible');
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
            $('styleSuggestionSection').style.display = 'none';
            return;
        }

        // 防抖：300ms 后发起请求
        suggestTimeout = setTimeout(() => {
            fetchSuggestions(text);
            getStyleSuggestions(); // 同时获取风格推荐
        }, 300);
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

// ==================== Layer Classification Features ====================

let currentLayers = {
    subject: '',
    environment: '',
    lighting: '',
    composition: '',
    quality: ''
};

// 风格推荐
async function getStyleSuggestions() {
    const chinese = $('posInput').value.trim();
    const styles = [...selectedStyles]; // 从全局变量获取当前选择的风格

    if (!chinese) return;

    try {
        const response = await fetch('/api/style-suggestion', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ chinese: chinese, styles: styles })
        });

        const data = await response.json();

        if (data.success) {
            // 显示冲突警告
            if (data.has_conflicts) {
                const conflictTexts = data.conflicts.map(c => `${c[0]} ↔ ${c[1]}（${c[2]}）`).join('、');
                $('conflictText').textContent = `风格冲突：${conflictTexts}`;
                $('styleConflictWarning').style.display = 'flex';
            } else {
                $('styleConflictWarning').style.display = 'none';
            }

            // 显示推荐
            if (data.recommendations.length > 0) {
                const recHtml = data.recommendations.map(r => `
                    <div class="style-rec-item" onclick="selectRecommendedStyle('${escapeHtml(r.name)}')" title="${escapeHtml(r.reason)}">
                        ${escapeHtml(r.name)}
                        <span class="style-rec-reason">${Math.round(r.confidence * 100)}%</span>
                    </div>
                `).join('');
                $('styleRecommendations').innerHTML = recHtml;
                $('styleSuggestionSection').style.display = 'block';
            } else {
                $('styleSuggestionSection').style.display = 'none';
            }
        }
    } catch (error) {
        console.error('Style suggestion error:', error);
    }
}

// 选择推荐的风格
function selectRecommendedStyle(styleName) {
    // 检查是否已选择
    if (selectedStyles.includes(styleName)) {
        showStatus(`风格「${styleName}」已选择`, 'info');
        return;
    }

    // 添加到已选风格
    if ($('styleMixMode').checked) {
        // 混合模式
        selectedStyles.push(styleName);
        updateSelectedStylesDisplay();
    } else {
        // 单选模式
        selectedStyles = [styleName];
        currentStyle = styleName;
        updateCurrentStyleDisplay(styleName);
    }

    showStatus(`已选择风格：${styleName}`, 'success');

    // 重新获取推荐
    getStyleSuggestions();
}

// 分层分析
async function classifyPrompt() {
    const chinese = $('posInput').value.trim();
    if (!chinese) {
        showStatus('请先输入中文描述', 'error');
        return;
    }

    $('classifyBtn').disabled = true;
    showStatus('正在分析 Prompt 层次...', 'loading');

    try {
        const response = await fetch('/api/classify', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ chinese: chinese })
        });

        const data = await response.json();

        if (data.success) {
            currentLayers = data.layers;
            displayLayers(data.layers);
            $('layerSection').style.display = 'block';
            showStatus('分层分析完成！', 'success');
        } else {
            showStatus(data.error || '分层失败', 'error');
        }
    } catch (error) {
        showStatus('网络错误：' + error.message, 'error');
    } finally {
        $('classifyBtn').disabled = false;
    }
}

// 显示分层结果
function displayLayers(layers) {
    $('layerSubject').textContent = layers.subject || '-';
    $('layerEnvironment').textContent = layers.environment || '-';
    $('layerLighting').textContent = layers.lighting || '-';
    $('layerComposition').textContent = layers.composition || '-';
    $('layerQuality').textContent = layers.quality || '-';
}

// 一键优化
async function optimizeLayers() {
    if (!currentLayers.subject && !currentLayers.environment) {
        showStatus('请先进行分层分析', 'error');
        return;
    }

    $('optimizeBtn').disabled = true;
    showStatus('正在优化 Prompt...', 'loading');

    try {
        const response = await fetch('/api/optimize', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ layers: currentLayers })
        });

        const data = await response.json();

        if (data.success) {
            currentLayers = data.layers;
            displayLayers(data.layers);

            // 如果有合并结果，更新输出框
            if (data.combined) {
                $('posOutput').value = data.combined;
            }

            showStatus('优化完成！', 'success');
        } else {
            showStatus(data.error || '优化失败', 'error');
        }
    } catch (error) {
        showStatus('网络错误：' + error.message, 'error');
    } finally {
        $('optimizeBtn').disabled = false;
    }
}

// 合并各层并复制
function combineLayers() {
    const parts = [];
    if (currentLayers.subject) parts.push(currentLayers.subject);
    if (currentLayers.environment) parts.push(currentLayers.environment);
    if (currentLayers.lighting) parts.push(currentLayers.lighting);
    if (currentLayers.composition) parts.push(currentLayers.composition);
    if (currentLayers.quality) parts.push(currentLayers.quality);

    const combined = parts.join(', ');

    if (combined) {
        copyToClipboard(combined);
        showStatus('已复制合并后的 Prompt', 'success');
    } else {
        showStatus('没有可合并的内容', 'error');
    }
}

// ==================== Export Features ====================

function openExportModal() {
    openModal('exportModal');
}

function getExportJSON() {
    return JSON.stringify({
        positive: $('posOutput').value,
        negative: $('negOutput').value,
        style: currentStyle,
        layers: currentLayers,
        timestamp: new Date().toISOString()
    }, null, 2);
}

function getExportTXT() {
    const pos = $('posOutput').value;
    const neg = $('negOutput').value;

    let content = `=== POSITIVE PROMPT ===\n`;
    if (currentLayers.subject) content += `[主体] ${currentLayers.subject}\n`;
    if (currentLayers.environment) content += `[环境] ${currentLayers.environment}\n`;
    if (currentLayers.lighting) content += `[光线] ${currentLayers.lighting}\n`;
    if (currentLayers.composition) content += `[构图] ${currentLayers.composition}\n`;
    if (currentLayers.quality) content += `[质量] ${currentLayers.quality}\n`;
    if (!currentLayers.subject && pos) content += `${pos}\n`;

    content += `\n=== NEGATIVE PROMPT ===\n${neg || '(无)'}\n`;
    content += `\n=== 风格 ===\n${currentStyle}\n`;
    content += `\n=== 导出时间 ===\n${new Date().toLocaleString()}\n`;

    return content;
}

function copyJSONToClipboard() {
    const json = getExportJSON();
    copyToClipboard(json);
    closeModal('exportModal');
}

function copyTXTToClipboard() {
    const txt = getExportTXT();
    copyToClipboard(txt);
    closeModal('exportModal');
}

function copyAllToClipboard() {
    const pos = $('posOutput').value;
    const neg = $('negOutput').value;
    const all = `Positive Prompt:\n${pos}\n\nNegative Prompt:\n${neg}`;
    copyToClipboard(all);
    closeModal('exportModal');
}

function exportAsJSON() {
    const json = getExportJSON();
    const blob = new Blob([json], { type: 'application/json' });
    downloadBlob(blob, `prompt-${Date.now()}.json`);
    closeModal('exportModal');
    showStatus('已下载 JSON 文件', 'success');
}

function exportAsTXT() {
    const txt = getExportTXT();
    const blob = new Blob([txt], { type: 'text/plain;charset=utf-8' });
    downloadBlob(blob, `prompt-${Date.now()}.txt`);
    closeModal('exportModal');
    showStatus('已下载 TXT 文件', 'success');
}

function downloadBlob(blob, filename) {
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
}

// ==================== Inpainting 修复助手 ====================

let selectedProblemType = '';

function openInpaintModal() {
    // 清空表单
    $('inpaintOriginalPrompt').value = '';
    $('inpaintOriginalNegative').value = '';
    $('inpaintStyle').value = currentStyle || '';
    $('inpaintProblemDesc').value = '';
    $('inpaintResults').style.display = 'none';
    $('problemSubtypeContainer').style.display = 'none';
    selectedProblemType = '';
    selectedProblemSubtype = '';
    updateProblemTypeButtons();
    openModal('inpaintModal');
}

function openInpaintFromHistory(id) {
    // 从历史记录加载
    fetch('/api/history')
        .then(r => r.json())
        .then(items => {
            const item = items.find(i => i.id === id);
            if (item) {
                $('inpaintOriginalPrompt').value = item.output_en || '';
                $('inpaintOriginalNegative').value = item.negative || '';
                $('inpaintStyle').value = item.style || '';
                $('inpaintProblemDesc').value = '';
                $('inpaintResults').style.display = 'none';
                $('problemSubtypeContainer').style.display = 'none';
                selectedProblemType = '';
                selectedProblemSubtype = '';
                updateProblemTypeButtons();
                openModal('inpaintModal');
            }
        });
}

// 问题细分选项
const PROBLEM_SUBTYPES = {
    '手部问题': [
        { id: 'extra_fingers', label: '多手指/多余手指', desc: '手指数量多于5根' },
        { id: 'missing_fingers', label: '手指缺失', desc: '手指数量少于5根' },
        { id: 'twisted_hand', label: '手部扭曲', desc: '手部姿势不自然' },
        { id: 'bad_gesture', label: '手势错误', desc: '手势与预期不符' }
    ],
    '面部问题': [
        { id: 'asymmetrical_face', label: '面部不对称', desc: '左右脸不协调' },
        { id: 'deformed_face', label: '面部崩坏', desc: '五官变形' },
        { id: 'bad_expression', label: '表情僵硬', desc: '表情不自然' }
    ],
    '眼睛问题': [
        { id: 'crossed_eyes', label: '斗鸡眼/斜视', desc: '眼睛朝向不一致' },
        { id: 'asymmetrical_eyes', label: '眼睛大小不一', desc: '左右眼不对称' },
        { id: 'dead_eyes', label: '眼神空洞', desc: '眼睛缺乏神采' }
    ],
    '肢体问题': [
        { id: 'extra_limbs', label: '多余肢体', desc: '多出手臂或腿' },
        { id: 'missing_limbs', label: '肢体缺失', desc: '缺少手臂或腿' },
        { id: 'bad_pose', label: '姿势错误', desc: '人体姿势不自然' }
    ],
    '头发问题': [
        { id: 'floating_hair', label: '悬浮头发', desc: '头发与头部分离' },
        { id: 'bad_hairline', label: '发际线错误', desc: '发际线位置不对' },
        { id: 'unnatural_hair', label: '头发不自然', desc: '头发流向异常' }
    ],
    '服装问题': [
        { id: 'clothing_mesh', label: '服装穿模', desc: '衣服与身体融合' },
        { id: 'wrong_color', label: '颜色错误', desc: '服装颜色与描述不符' },
        { id: 'missing_clothes', label: '服装缺失', desc: '部分服装未生成' }
    ],
    '背景问题': [
        { id: 'extra_people', label: '多余人物', desc: '背景有不该有的人' },
        { id: 'extra_objects', label: '多余物体', desc: '背景有不该有的东西' },
        { id: 'inconsistent_style', label: '风格不一致', desc: '背景与主体风格冲突' }
    ]
};

let selectedProblemSubtype = '';

function selectProblemType(type) {
    selectedProblemType = type;
    selectedProblemSubtype = '';
    updateProblemTypeButtons();
    updateProblemSubtypes(type);
}

function updateProblemSubtypes(type) {
    const container = $('problemSubtypeContainer');
    const grid = $('problemSubtypeGrid');

    const subtypes = PROBLEM_SUBTYPES[type];

    if (subtypes && subtypes.length > 0) {
        grid.innerHTML = subtypes.map(st => `
            <button class="problem-subtype-btn" data-subtype="${st.id}" data-desc="${st.desc}" onclick="selectProblemSubtype('${st.id}', '${st.desc}')">
                ${st.label}
            </button>
        `).join('');
        container.style.display = 'block';
    } else {
        container.style.display = 'none';
    }
}

function selectProblemSubtype(subtype, desc) {
    selectedProblemSubtype = subtype;
    // 自动填充描述
    $('inpaintProblemDesc').value = desc;
    // 更新按钮状态
    document.querySelectorAll('.problem-subtype-btn').forEach(btn => {
        if (btn.dataset.subtype === subtype) {
            btn.classList.add('active');
        } else {
            btn.classList.remove('active');
        }
    });
}

function updateProblemTypeButtons() {
    document.querySelectorAll('.problem-type-btn').forEach(btn => {
        if (btn.dataset.type === selectedProblemType) {
            btn.classList.add('active');
        } else {
            btn.classList.remove('active');
        }
    });
}

async function generateInpaintPrompt() {
    const originalPrompt = $('inpaintOriginalPrompt').value.trim();
    const problemDescription = $('inpaintProblemDesc').value.trim();
    const style = $('inpaintStyle').value.trim() || '无';

    if (!originalPrompt) {
        showStatus('请输入原 Prompt', 'error');
        return;
    }

    if (!selectedProblemType) {
        showStatus('请选择问题类型', 'error');
        return;
    }

    const btn = $('generateInpaintBtn');
    btn.disabled = true;
    btn.textContent = '生成中...';

    try {
        const response = await fetch('/api/inpaint', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                original_prompt: originalPrompt,
                problem_type: selectedProblemType,
                problem_subtype: selectedProblemSubtype,
                problem_description: problemDescription,
                style: style
            })
        });

        const data = await response.json();

        if (data.success) {
            $('inpaintPositiveOutput').value = data.positive;
            $('inpaintNegativeOutput').value = data.negative;
            $('inpaintTips').innerHTML = `
                <div class="inpaint-tip-item">
                    <strong>💡 使用建议：</strong>${data.tips}
                </div>
                <div class="inpaint-tip-item">
                    <strong>🎨 推荐重绘强度：</strong>${data.denoising_strength}
                    <span class="form-hint">（数值越高变化越大，0.4-0.6 通常效果较好）</span>
                </div>
            `;
            $('inpaintResults').style.display = 'block';
            showStatus('修复 Prompt 生成成功', 'success');
        } else {
            showStatus('生成失败：' + data.error, 'error');
        }
    } catch (err) {
        showStatus('生成失败，请稍后重试', 'error');
        console.error('Inpaint generation error:', err);
    } finally {
        btn.disabled = false;
        btn.textContent = '✨ 生成修复 Prompt';
    }
}

// 从当前输出框打开修复助手
function openInpaintFromOutput() {
    const posPrompt = $('posOutput').value.trim();
    const negPrompt = $('negOutput').value.trim();

    if (!posPrompt) {
        showStatus('请先生成 Prompt', 'error');
        return;
    }

    $('inpaintOriginalPrompt').value = posPrompt;
    $('inpaintOriginalNegative').value = negPrompt;
    $('inpaintStyle').value = currentStyle || '';
    $('inpaintProblemDesc').value = '';
    $('inpaintResults').style.display = 'none';
    $('problemSubtypeContainer').style.display = 'none';
    selectedProblemType = '';
    selectedProblemSubtype = '';
    updateProblemTypeButtons();
    openModal('inpaintModal');
}

// 一键复制全部修复 Prompt
function copyInpaintAll() {
    const positive = $('inpaintPositiveOutput').value;
    const negative = $('inpaintNegativeOutput').value;

    const fullText = `Positive:\n${positive}\n\nNegative:\n${negative}`;

    copyToClipboard(fullText);
    showStatus('已复制全部修复 Prompt', 'success');
}

// 应用修复 Prompt 到主界面
function applyInpaintToMain() {
    const positive = $('inpaintPositiveOutput').value;
    const negative = $('inpaintNegativeOutput').value;

    if (!positive) {
        showStatus('没有可应用的修复 Prompt', 'error');
        return;
    }

    const currentPos = $('posOutput').value.trim();

    // 如果主界面已有内容，询问用户
    if (currentPos) {
        const overwrite = confirm('主界面已有 Prompt，是否覆盖？\n\n点击"取消"将追加到现有 Prompt 后面。');
        if (overwrite) {
            $('posOutput').value = positive;
            if (negative) {
                $('negOutput').value = negative;
            }
        } else {
            // 追加模式
            $('posOutput').value = currentPos + '\n\n--- 修复 Prompt ---\n' + positive;
            const currentNeg = $('negOutput').value.trim();
            if (negative) {
                $('negOutput').value = currentNeg ? currentNeg + ', ' + negative : negative;
            }
        }
    } else {
        // 直接填充
        $('posOutput').value = positive;
        if (negative) {
            $('negOutput').value = negative;
        }
    }

    closeModal('inpaintModal');
    showStatus('已应用到主界面', 'success');
}

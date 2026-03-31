// Word Bank Module - IIFE Pattern
// 词库功能模块 - 点击中文词插入英文到 posOutput

const WordBankModule = (function() {
    // ==================== Utils Shortcuts ====================
    const { $, showStatus, escapeHtml, escapeJsAttr } = Utils;

    // ==================== Private State ====================
    let wordbank = [];
    let cache = null; // 会话缓存

    // ==================== Word Bank Loading ====================
    async function loadWordbank() {
        // 会话缓存
        if (cache) return cache;

        // 优先使用页面预加载的数据
        const preloadEl = $('wordbank-data');
        if (preloadEl && preloadEl.textContent) {
            try {
                wordbank = JSON.parse(preloadEl.textContent);
                cache = wordbank;
                return wordbank;
            } catch (e) {
                console.error('Failed to parse preload wordbank:', e);
            }
        }

        // 回退到 API 加载
        try {
            const response = await fetch('/api/wordbank');
            wordbank = await response.json();
            cache = wordbank;
            return wordbank;
        } catch (err) {
            console.error('Failed to load wordbank:', err);
            wordbank = [];
            return [];
        }
    }

    // ==================== Render Functions ====================
    function renderWordbank() {
        const container = $('wordbankContainer');
        if (!container) return;

        if (wordbank.length === 0) {
            container.innerHTML = `
                <div class="empty-state">
                    <div class="empty-state-icon">📦</div>
                    <div class="empty-state-text">暂无词库</div>
                    <div class="empty-state-hint">词库数据加载中...</div>
                </div>
            `;
            return;
        }

        let html = '<div class="wordbank-tabs">';

        // 渲染分类标签
        wordbank.forEach((cat, index) => {
            html += `<button class="wordbank-tab ${index === 0 ? 'active' : ''}"
                        data-category="${index}">
                        ${escapeHtml(cat.category)}
                    </button>`;
        });

        html += '</div><div class="wordbank-content">';

        // 渲染每个分类的词汇 - 显示中文，点击插入英文
        wordbank.forEach((cat, index) => {
            html += `<div class="wordbank-category ${index === 0 ? 'show' : 'hide'}"
                     data-category-index="${index}">
                        <div class="word-grid">`;

            cat.words.forEach(item => {
                // data-en 存储英文，按钮显示中文
                // 使用 escapeJsAttr 处理 onclick 参数，避免逗号/单引号打断 JavaScript
                const enAttr = escapeJsAttr(item.en);
                const zhAttr = escapeJsAttr(item.zh);
                html += `<button class="word-btn"
                              data-en="${escapeHtml(item.en)}"
                              data-zh="${escapeHtml(item.zh)}"
                              onclick="WordBankModule.insertWord('${enAttr}', '${zhAttr}')">
                              ${escapeHtml(item.zh)}
                         </button>`;
            });

            html += `</div></div>`;
        });

        html += '</div>';
        container.innerHTML = html;

        // 绑定标签切换事件
        bindTabEvents();
    }

    // ==================== Tab Events ====================
    function bindTabEvents() {
        const tabs = document.querySelectorAll('.wordbank-tab');
        tabs.forEach(tab => {
            tab.addEventListener('click', () => {
                // 移除所有激活状态
                tabs.forEach(t => t.classList.remove('active'));
                document.querySelectorAll('.wordbank-category').forEach(c => {
                    c.classList.remove('show');
                    c.classList.add('hide');
                });

                // 激活当前标签
                tab.classList.add('active');
                const categoryIndex = tab.dataset.category;
                const targetCategory = document.querySelector(`.wordbank-category[data-category-index="${categoryIndex}"]`);
                if (targetCategory) {
                    targetCategory.classList.remove('hide');
                    targetCategory.classList.add('show');
                }
            });
        });
    }

    // ==================== Word Insertion ====================
    function insertWord(enWord, zhWord) {
        // 插入到英文输出框 posOutput
        const targetInput = $('posOutput');

        if (!targetInput) {
            showStatus('输出框不存在', 'error');
            return;
        }

        // 在光标位置插入词汇（带逗号和空格）
        const startPos = targetInput.selectionStart;
        const endPos = targetInput.selectionEnd;
        const currentValue = targetInput.value;

        // 添加逗号和空格分隔符
        let wordToInsert = ', ' + enWord;

        // 如果是开头或者前面已经是逗号/空格，去掉前导逗号
        if (startPos === 0 || !currentValue || currentValue.trim() === '') {
            wordToInsert = enWord;
        } else {
            const beforeChar = currentValue.charAt(startPos - 1);
            // 如果前面是逗号或空格，只加空格
            if (beforeChar === ',' || beforeChar === ' ' || beforeChar === '\n') {
                wordToInsert = ' ' + enWord;
            }
        }

        targetInput.value = currentValue.substring(0, startPos) +
                           wordToInsert +
                           currentValue.substring(endPos);

        // 移动光标到插入词之后
        const newCursorPos = startPos + wordToInsert.length;
        targetInput.selectionStart = newCursorPos;
        targetInput.selectionEnd = newCursorPos;

        // 自动聚焦
        targetInput.focus();

        showStatus(`已插入：${zhWord} → ${enWord}`, 'success');
    }

    // ==================== Modal Functions ====================
    function openWordbankModal() {
        loadWordbank().then(renderWordbank);
        $('wordbankModal').classList.add('show');
    }

    // ==================== Initialization ====================
    function init() {
        // 预加载词库到缓存
        loadWordbank();
    }

    // ==================== Public API ====================
    return {
        init,
        loadWordbank,
        insertWord,
        openWordbankModal
    };
})();

// Initialize on DOM ready
document.addEventListener('DOMContentLoaded', () => {
    WordBankModule.init();
});

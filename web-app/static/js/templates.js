// Templates Module - IIFE Pattern
// 模板库功能模块

const TemplatesModule = (function() {
    // ==================== Private State ====================
    let templates = [];
    let cache = null; // 会话缓存

    // ==================== Utility Functions ====================
    function $(id) {
        return document.getElementById(id);
    }

    function escapeHtml(text) {
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    }

    function showStatus(message, type = 'loading') {
        const statusEl = $('statusText');
        if (statusEl) {
            statusEl.textContent = message;
            statusEl.className = '';
            statusEl.classList.add(type);
        }
    }

    // ==================== Template Loading ====================
    async function loadTemplates() {
        // 会话缓存
        if (cache) return cache;

        try {
            const response = await fetch('/api/templates');
            templates = await response.json();
            cache = templates;
            return templates;
        } catch (err) {
            console.error('Failed to load templates:', err);
            templates = [];
            return [];
        }
    }

    // ==================== Render Functions ====================
    function renderTemplateList() {
        const container = $('templateList');
        if (!container) return;

        if (templates.length === 0) {
            container.innerHTML = `
                <div class="empty-state">
                    <div class="empty-state-icon">📦</div>
                    <div class="empty-state-text">暂无模板</div>
                    <div class="empty-state-hint">点击"新建模板"创建你的第一个 Prompt 模板</div>
                    <button class="btn btn-primary" onclick="TemplatesModule.openNewModal()">✨ 新建模板</button>
                </div>
            `;
            return;
        }

        // 按分类分组
        const grouped = {};
        templates.forEach(t => {
            const cat = t.category || '未分类';
            if (!grouped[cat]) grouped[cat] = [];
            grouped[cat].push(t);
        });

        let html = '';
        for (const [category, items] of Object.entries(grouped)) {
            html += `<div class="template-category">
                <h4 class="template-category-title">${escapeHtml(category)}</h4>
                <div class="template-grid">`;

            items.forEach(t => {
                html += `
                    <div class="template-card" data-id="${t.id}">
                        <div class="template-card-header">
                            <span class="template-name">${escapeHtml(t.name)}</span>
                            ${!t.isBuiltIn ? `
                                <div class="template-card-actions">
                                    <button class="btn-icon btn-sm" onclick="TemplatesModule.editTemplate('${t.id}')" title="编辑">✏️</button>
                                    <button class="btn-icon btn-sm" onclick="TemplatesModule.deleteTemplate('${t.id}')" title="删除">🗑️</button>
                                </div>
                            ` : ''}
                        </div>
                        <div class="template-card-content">${escapeHtml(t.content.substring(0, 80))}${t.content.length > 80 ? '...' : ''}</div>
                        <div class="template-card-footer">
                            <button class="btn btn-sm btn-primary" onclick="TemplatesModule.applyTemplate('${t.id}')">✨ 应用</button>
                        </div>
                    </div>
                `;
            });

            html += `</div></div>`;
        }

        container.innerHTML = html;
    }

    // ==================== Template Actions ====================
    function applyTemplate(id) {
        const posInput = $('posInput');
        if (!posInput) {
            showStatus('输入框不存在', 'error');
            return;
        }

        const template = templates.find(t => t.id === id);
        if (!template) {
            showStatus('模板不存在', 'error');
            return;
        }

        // 模板应用到中文输入框，用户填空后点击生成
        // 追加模式
        if (posInput.value.trim()) {
            posInput.value += '\n' + template.content;
        } else {
            posInput.value = template.content;
        }

        // 自动聚焦
        posInput.focus();

        showStatus('已应用模板：' + template.name + '，请填空后点击生成', 'success');

        // 关闭模态框
        closeModal('templatesModal');
    }

    async function saveTemplate(name, content, category, tags) {
        try {
            const response = await fetch('/api/templates', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ name, content, category, tags })
            });

            const data = await response.json();

            if (data.success) {
                showStatus('模板已保存', 'success');
                // 清除缓存，重新加载
                cache = null;
                await loadTemplates();
                renderTemplateList();
                closeModal('newTemplateModal');
                return true;
            } else {
                showStatus('保存失败：' + data.error, 'error');
                return false;
            }
        } catch (err) {
            showStatus('网络错误：' + err.message, 'error');
            return false;
        }
    }

    async function deleteTemplate(id) {
        if (!confirm('确定要删除这个模板吗？')) return;

        try {
            const response = await fetch(`/api/templates/${id}`, { method: 'DELETE' });
            const data = await response.json();

            if (data.success) {
                showStatus('模板已删除', 'success');
                cache = null;
                await loadTemplates();
                renderTemplateList();
            } else {
                showStatus('删除失败：' + data.error, 'error');
            }
        } catch (err) {
            showStatus('网络错误：' + err.message, 'error');
        }
    }

    function editTemplate(id) {
        const template = templates.find(t => t.id === id);
        if (!template) return;

        // 填充编辑表单
        $('editTemplateId').value = id;
        $('editTemplateName').value = template.name;
        $('editTemplateContent').value = template.content;
        $('editTemplateCategory').value = template.category || '未分类';

        openModal('editTemplateModal');
    }

    async function updateTemplate(id, name, content, category) {
        try {
            const response = await fetch(`/api/templates/${id}`, {
                method: 'PUT',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ name, content, category })
            });

            const data = await response.json();

            if (data.success) {
                showStatus('模板已更新', 'success');
                cache = null;
                await loadTemplates();
                renderTemplateList();
                closeModal('editTemplateModal');
                return true;
            } else {
                showStatus('更新失败：' + data.error, 'error');
                return false;
            }
        } catch (err) {
            showStatus('网络错误：' + err.message, 'error');
            return false;
        }
    }

    // ==================== Modal Functions ====================
    function openTemplatesModal() {
        loadTemplates().then(renderTemplateList);
        $('templatesModal').classList.add('show');
    }

    function openNewModal() {
        $('newTemplateName').value = '';
        $('newTemplateContent').value = '';
        $('newTemplateCategory').value = '未分类';
        $('newTemplateModal').classList.add('show');
    }

    // ==================== Event Binding ====================
    function bindEvents() {
        // 新建模板表单提交
        const newForm = $('newTemplateForm');
        if (newForm) {
            newForm.addEventListener('submit', (e) => {
                e.preventDefault();
                const name = $('newTemplateName').value.trim();
                const content = $('newTemplateContent').value.trim();
                const category = $('newTemplateCategory').value;
                saveTemplate(name, content, category, []);
            });
        }

        // 编辑模板表单提交
        const editForm = $('editTemplateForm');
        if (editForm) {
            editForm.addEventListener('submit', (e) => {
                e.preventDefault();
                const id = $('editTemplateId').value;
                const name = $('editTemplateName').value.trim();
                const content = $('editTemplateContent').value.trim();
                const category = $('editTemplateCategory').value;
                updateTemplate(id, name, content, category);
            });
        }
    }

    // ==================== Initialization ====================
    function init() {
        bindEvents();
    }

    // ==================== Public API ====================
    return {
        init,
        loadTemplates,
        applyTemplate,
        saveTemplate,
        deleteTemplate,
        editTemplate,
        openTemplatesModal,
        openNewModal
    };
})();

// Initialize on DOM ready
document.addEventListener('DOMContentLoaded', () => {
    TemplatesModule.init();
});

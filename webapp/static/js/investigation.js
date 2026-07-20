/* webapp/static/js/investigation.js */

// ====== Lógica da Página "Nova Investigação" ======
const targetTypeSelect = document.getElementById('targetType');
if (targetTypeSelect) {
    const toolsCheckboxesContainer = document.getElementById('toolsCheckboxes');
    const toolsListDiv = document.getElementById('toolsList');
    const toolsHelpText = document.getElementById('toolsHelpText');
    const submitBtn = document.getElementById('submitBtn');
    const form = document.getElementById('newInvestigationForm');
    
    // Atualiza a lista de ferramentas ao mudar o tipo de alvo
    targetTypeSelect.addEventListener('change', (e) => {
        const selectedType = e.target.value;
        toolsCheckboxesContainer.innerHTML = '';
        
        // availableTools é injetado no HTML via script template
        const compatibleTools = availableTools.filter(t => t.targets.includes(selectedType));
        
        if (compatibleTools.length === 0) {
            toolsHelpText.classList.remove('d-none');
            toolsHelpText.className = 'alert alert-warning py-2 mt-2';
            toolsHelpText.innerHTML = '<i class="bi bi-exclamation-triangle me-1"></i> Nenhuma ferramenta habilitada suporta este tipo de alvo.';
            toolsListDiv.classList.add('d-none');
            submitBtn.disabled = true;
            return;
        }
        
        toolsHelpText.classList.add('d-none');
        toolsListDiv.classList.remove('d-none');
        
        let hasInstalledTool = false;
        
        compatibleTools.forEach(tool => {
            const isInstalled = tool.installed;
            if (isInstalled) hasInstalledTool = true;
            
            const col = document.createElement('div');
            col.className = 'col-md-6 mb-2';
            col.innerHTML = `
                <div class="form-check form-switch p-3 border rounded ${isInstalled ? 'border-primary' : 'border-secondary opacity-50'}">
                    <input class="form-check-input tool-checkbox ms-0 me-2" type="checkbox" 
                           id="tool-${tool.id}" value="${tool.id}" 
                           ${isInstalled ? 'checked' : 'disabled'}>
                    <label class="form-check-label w-100 fw-bold" for="tool-${tool.id}">
                        ${tool.name}
                        ${!isInstalled ? '<span class="badge bg-danger float-end">Não Instalada</span>' : ''}
                    </label>
                </div>
            `;
            toolsCheckboxesContainer.appendChild(col);
        });
        
        submitBtn.disabled = !hasInstalledTool;
    });

    // Submissão do formulário
    form.addEventListener('submit', async (e) => {
        e.preventDefault();
        
        const target = document.getElementById('target').value;
        const targetType = targetTypeSelect.value;
        const description = document.getElementById('description').value;
        
        const selectedTools = Array.from(document.querySelectorAll('.tool-checkbox:checked')).map(cb => cb.value);
        
        if (selectedTools.length === 0) {
            showToast('Selecione ao menos uma ferramenta instalada.', 'warning');
            return;
        }
        
        submitBtn.disabled = true;
        submitBtn.innerHTML = '<span class="spinner-border spinner-border-sm me-2"></span> Iniciando...';
        
        try {
            const response = await fetch('/investigations/api/create', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    target: target,
                    target_type: targetType,
                    description: description,
                    tools: selectedTools
                })
            });
            
            const data = await response.json();
            
            if (data.success) {
                window.location.href = `/investigations/${data.data.id}`;
            } else {
                showToast(data.message, 'danger');
                submitBtn.disabled = false;
                submitBtn.innerHTML = '<i class="bi bi-play-circle me-2"></i> Iniciar Investigação';
            }
        } catch (err) {
            showToast('Erro de comunicação com o servidor.', 'danger');
            submitBtn.disabled = false;
            submitBtn.innerHTML = '<i class="bi bi-play-circle me-2"></i> Iniciar Investigação';
        }
    });
}

// ====== Lógica da Página "Detalhes da Investigação" (WebSocket) ======
if (typeof INVESTIGATION_ID !== 'undefined') {
    const liveLogs = document.getElementById('liveLogs');
    const statusBadge = document.getElementById('statusBadge');
    let socket = null;

    // Conectar WebSocket apenas se estiver rodando
    function connectWebSocket() {
        const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
        socket = new WebSocket(`${protocol}//${window.location.host}/ws`);
        
        socket.onopen = () => {
            appendLog('[Sistema] Conectado ao serviço de logs em tempo real.');
        };
        
        socket.onmessage = (event) => {
            const msg = JSON.parse(event.data);
            if (msg.investigation_id !== INVESTIGATION_ID) return;
            
            if (msg.event === 'log') {
                appendLog(msg.data.message);
            } else if (msg.event === 'tool_start') {
                updateToolStatus(msg.data.tool, 'running');
            } else if (msg.event === 'tool_done') {
                updateToolStatus(msg.data.tool, msg.data.status);
            } else if (msg.event === 'complete') {
                handleCompletion(msg.data);
            }
        };
        
        socket.onclose = () => {
            appendLog('[Sistema] Conexão encerrada.');
        };
    }

    function appendLog(message) {
        if (!liveLogs) return;
        const line = document.createElement('div');
        line.textContent = `[${new Date().toLocaleTimeString()}] ${message}`;
        liveLogs.appendChild(line);
        liveLogs.scrollTop = liveLogs.scrollHeight;
    }

    function updateToolStatus(toolId, status) {
        const statusCell = document.querySelector(`#tool-row-${toolId} .tool-status`);
        if (!statusCell) return;
        
        if (status === 'running') {
            statusCell.innerHTML = '<span class="text-warning"><i class="bi bi-arrow-repeat spin"></i> Rodando</span>';
        } else if (status === 'completed' || status === 'found') {
            statusCell.innerHTML = '<span class="text-success"><i class="bi bi-check-circle"></i> Concluído</span>';
        } else if (status === 'error' || status === 'timeout') {
            statusCell.innerHTML = '<span class="text-danger"><i class="bi bi-exclamation-triangle"></i> Erro</span>';
        } else {
            statusCell.innerHTML = `<span class="text-muted">${status}</span>`;
        }
    }

    function handleCompletion(data) {
        // Atualiza status geral
        if (data.status === 'completed') {
            statusBadge.innerHTML = '<span class="badge bg-success">Concluída</span>';
        } else {
            statusBadge.innerHTML = '<span class="badge bg-danger">Erro</span>';
        }
        
        appendLog(`[Sistema] Investigação finalizada. Atualizando página em 3 segundos...`);
        
        // Recarrega a página para pegar dados finais do banco
        setTimeout(() => {
            window.location.reload();
        }, 3000);
    }

    // Iniciar WebSocket se estiver rodando
    if (INITIAL_STATUS === 'running') {
        connectWebSocket();
        
        // Botão de cancelar
        const cancelBtn = document.getElementById('cancelBtn');
        if (cancelBtn) {
            cancelBtn.addEventListener('click', async () => {
                if (confirm('Tem certeza que deseja cancelar esta investigação?')) {
                    cancelBtn.disabled = true;
                    try {
                        const res = await fetch(`/investigations/api/${INVESTIGATION_ID}/cancel`, { method: 'POST' });
                        if (res.ok) {
                            showToast('Cancelamento solicitado.', 'warning');
                        }
                    } catch (e) {
                        cancelBtn.disabled = false;
                        showToast('Erro ao cancelar.', 'danger');
                    }
                }
            });
        }
    }
    
    // Geração de relatório PDF
    const genReportBtn = document.getElementById('generateReportBtn');
    if (genReportBtn) {
        genReportBtn.addEventListener('click', async () => {
            const originalHtml = genReportBtn.innerHTML;
            genReportBtn.disabled = true;
            genReportBtn.innerHTML = '<span class="spinner-border spinner-border-sm me-1"></span> Gerando...';
            
            try {
                const res = await fetch(`/reports/api/generate/${INVESTIGATION_ID}`, { method: 'POST' });
                const data = await res.json();
                
                if (data.success) {
                    showToast(data.message, 'success');
                    // Transformar botão em link de download
                    genReportBtn.outerHTML = `
                        <a href="/reports/download/${INVESTIGATION_ID}" class="btn btn-sm btn-outline-success">
                            <i class="bi bi-download"></i> Baixar Relatório
                        </a>`;
                } else {
                    showToast(data.message, 'danger');
                    genReportBtn.disabled = false;
                    genReportBtn.innerHTML = originalHtml;
                }
            } catch (e) {
                showToast('Erro de conexão ao gerar relatório.', 'danger');
                genReportBtn.disabled = false;
                genReportBtn.innerHTML = originalHtml;
            }
        });
    }
}

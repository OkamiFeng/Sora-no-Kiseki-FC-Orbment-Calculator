const API_BASE = 'http://127.0.0.1:8000';

let appData = {
    characters: {},
    orbments: {},
    arts: []
};

let currentState = {
    selectedChar: null,
    orbmentConfig: {}, // "line-slot" : "orbmentName"
    selectedSlot: null // {lineId, slotIndex} stored when opening modal
};

document.addEventListener('DOMContentLoaded', async () => {
    await fetchInitialData();
    setupEventListeners();
});

async function fetchInitialData() {
    try {
        const res = await fetch(`${API_BASE}/data`);
        const data = await res.json();
        appData = data;
        populateCharacterSelect();
    } catch (err) {
        console.error("Failed to load data:", err);
    }
}

function populateCharacterSelect() {
    const select = document.getElementById('character-select');
    select.innerHTML = '<option value="" disabled selected>选择角色</option>';

    Object.keys(appData.characters).forEach(name => {
        const opt = document.createElement('option');
        opt.value = name;
        opt.textContent = name;
        select.appendChild(opt);
    });
}

function setupEventListeners() {
    document.getElementById('character-select').addEventListener('change', (e) => {
        selectCharacter(e.target.value);
    });

    // Modal close
    document.getElementById('close-modal').addEventListener('click', closeModal);
    document.querySelector('.modal').addEventListener('click', (e) => {
        if (e.target.classList.contains('modal')) closeModal();
    });

    // Modal Search & Filter
    document.getElementById('orbment-search').addEventListener('input', filterOrbments);
    document.getElementById('element-filters').addEventListener('click', (e) => {
        if (e.target.classList.contains('filter-btn')) {
            document.querySelectorAll('.filter-btn').forEach(b => b.classList.remove('active'));
            e.target.classList.add('active');
            filterOrbments();
        }
    });

    // Suggestion Modal
    document.getElementById('btn-suggest').addEventListener('click', openSuggestionModal);
    document.getElementById('close-suggestion-modal').addEventListener('click', closeSuggestionModal);
    document.getElementById('arts-search').addEventListener('input', filterArtsSelection);
    document.getElementById('btn-generate-setup').addEventListener('click', generateSetup);
}

// Suggestion Logic State
let selectedDesiredArts = new Set();

function openSuggestionModal() {
    if (!currentState.selectedChar) {
        alert("请先选择一个角色.");
        return;
    }
    document.getElementById('suggestion-modal').classList.remove('hidden');
    selectedDesiredArts.clear();
    renderArtsSelection();
}

function closeSuggestionModal() {
    document.getElementById('suggestion-modal').classList.add('hidden');
}

function renderArtsSelection() {
    const grid = document.getElementById('arts-selection-grid');
    grid.innerHTML = '';
    const search = document.getElementById('arts-search').value.toLowerCase();

    appData.arts.forEach(art => {
        if (search && !art.name.toLowerCase().includes(search)) return;

        const item = document.createElement('div');
        item.className = 'art-select-item';
        if (selectedDesiredArts.has(art.name)) item.classList.add('selected');

        // Element indicator mapping
        const elemMap = { '地': 'Earth', '水': 'Water', '火': 'Fire', '风': 'Wind', '时': 'Time', '空': 'Space', '幻': 'Mirage' };
        const engElem = elemMap[art.element] || 'Time';
        item.style.borderLeft = `3px solid var(--elem-${engElem.toLowerCase()})`;


        item.innerHTML = `
            <span class="name">${art.name}</span>
            <small style="margin-left:auto; opacity:0.6;">${art.element}</small>
        `;

        item.addEventListener('click', () => {
            if (selectedDesiredArts.has(art.name)) {
                selectedDesiredArts.delete(art.name);
                item.classList.remove('selected');
            } else {
                selectedDesiredArts.add(art.name);
                item.classList.add('selected');
            }
        });

        grid.appendChild(item);
    });
}

function filterArtsSelection() {
    renderArtsSelection();
}

async function generateSetup() {
    if (selectedDesiredArts.size === 0) {
        alert("请至少选择一个目标魔法.");
        return;
    }

    document.getElementById('btn-generate-setup').textContent = "计算中...";

    try {
        const res = await fetch(`${API_BASE}/suggest`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                character: currentState.selectedChar,
                desired_arts: Array.from(selectedDesiredArts)
            })
        });

        if (!res.ok) {
            alert("找不到满足这些魔法的配装方案.");
            document.getElementById('btn-generate-setup').textContent = "生成配置";
            return;
        }

        const data = await res.json();
        // Apply config
        currentState.orbmentConfig = data.config;
        renderLines(currentState.selectedChar);
        updateResults();
        closeSuggestionModal();

    } catch (err) {
        console.error(err);
        alert("生成配置时发生错误.");
    } finally {
        document.getElementById('btn-generate-setup').textContent = "生成配置";
    }
}


function selectCharacter(name) {
    currentState.selectedChar = name;
    // Reset config when char changes
    currentState.orbmentConfig = {};
    renderLines(name);
    updateResults(); // Clear results
}

function renderLines(charName) {
    const container = document.getElementById('orbment-lines-container');
    container.innerHTML = '';

    // Header with Clear All
    const headerRow = document.createElement('div');
    headerRow.style.display = 'flex';
    headerRow.style.justifyContent = 'space-between';
    headerRow.style.alignItems = 'center';
    headerRow.style.marginBottom = '1rem';

    headerRow.innerHTML = `<h3>结晶孔配置</h3>`;

    const clearBtn = document.createElement('button');
    clearBtn.textContent = "清空所有";
    clearBtn.className = 'action-btn';
    clearBtn.style.fontSize = '0.8rem';
    clearBtn.onclick = () => {
        if (confirm("确定要清空当前角色的所有回路吗？")) {
            currentState.orbmentConfig = {};
            renderLines(charName);
            updateResults();
        }
    };
    headerRow.appendChild(clearBtn);
    container.appendChild(headerRow);

    const charLines = appData.characters[charName].lines;

    Object.keys(charLines).forEach(lineId => {
        const slots = charLines[lineId];

        const lineGroup = document.createElement('div');
        lineGroup.className = 'line-group';

        const label = document.createElement('div');
        label.className = 'line-label';
        label.textContent = lineId === "0" ? "中央孔" : `Line ${lineId}`;
        lineGroup.appendChild(label);

        const track = document.createElement('div');
        track.className = 'slots-track';

        slots.forEach((restriction, index) => {
            const slot = document.createElement('div');
            slot.className = 'slot';
            // Add restriction class/attribute
            if (restriction !== 'All') {
                slot.classList.add('restricted');
                slot.dataset.restriction = restriction;
            }

            // Check if filled
            const configKey = `${lineId}-${index}`;
            const currentOrbName = currentState.orbmentConfig[configKey];
            let tooltip = '';

            if (currentOrbName) {
                const orbData = appData.orbments[currentOrbName];
                if (orbData) {
                    const attrStr = Object.entries(orbData.attributes)
                        .map(([k, v]) => `${k} x${v}`)
                        .join('\n');
                    tooltip = `${orbData.name}\n${orbData.effect}\n---\n${attrStr}`;
                }
            }

            slot.innerHTML = `
                <div class="slot-content ${currentOrbName ? '' : 'empty'}" title="${tooltip}">
                    ${currentOrbName ? formatOrbName(currentOrbName) : (restriction === 'All' ? 'ANY' : restriction)}
                </div>
            `;

            // Add title to slot as well for easier hovering
            if (tooltip) slot.title = tooltip;

            slot.addEventListener('click', () => openOrbmentModal(lineId, index, restriction));
            track.appendChild(slot);
        });

        lineGroup.appendChild(track);
        container.appendChild(lineGroup);
    });
}

function formatOrbName(name) {
    // Shorten if too long?
    if (name.length > 4) return name.substring(0, 3) + '..';
    return name;
}

function openOrbmentModal(lineId, slotIndex, restriction) {
    currentState.selectedSlot = { lineId, slotIndex, restriction };
    const modal = document.getElementById('orbment-modal');
    modal.classList.remove('hidden');

    // Reset filters
    document.getElementById('orbment-search').value = '';
    document.querySelectorAll('.filter-btn').forEach(b => b.classList.remove('active'));
    document.querySelector('.filter-btn[data-element="all"]').classList.add('active');

    // If slot has restriction, maybe pre-select that filter?
    if (restriction !== 'All') {
        const btn = document.querySelector(`.filter-btn[data-element="${restriction}"]`);
        if (btn) {
            document.querySelectorAll('.filter-btn').forEach(b => b.classList.remove('active'));
            btn.classList.add('active');
        }
    }

    renderOrbmentList();
}

function closeModal() {
    document.getElementById('orbment-modal').classList.add('hidden');
    currentState.selectedSlot = null;
}

function renderOrbmentList() {
    const grid = document.getElementById('orbment-grid');
    grid.innerHTML = '';

    const search = document.getElementById('orbment-search').value.toLowerCase();
    const activeFilter = document.querySelector('.filter-btn.active').dataset.element;
    const restriction = currentState.selectedSlot ? currentState.selectedSlot.restriction : 'All';

    // Sort Order: Earth, Water, Fire, Wind, Time, Space, Mirage
    const elemOrder = { 'Earth': 1, 'Water': 2, 'Fire': 3, 'Wind': 4, 'Time': 5, 'Space': 6, 'Mirage': 7 };

    const sortedOrbments = Object.values(appData.orbments).sort((a, b) => {
        // First sort by Element Order
        const orderA = elemOrder[a.element] || 99;
        const orderB = elemOrder[b.element] || 99;
        if (orderA !== orderB) return orderA - orderB;

        // Then by name length (simulating tier 1, 2, 3...) or alphabetical?
        // Let's rely on name or value magnitude if possible, but alphabetical is fine.
        return a.name.localeCompare(b.name);
    });

    sortedOrbments.forEach(orb => {
        // 1. Filter by search
        if (search && !orb.name.toLowerCase().includes(search)) return;

        // 2. Filter by UI Filter Tab
        if (activeFilter !== 'all' && orb.element !== activeFilter) return;

        // 3. Filter by Slot Restriction
        if (restriction !== 'All' && orb.element !== restriction) return;

        // 4. Filter by Uniqueness (New Requirement)
        // Check if orbname is already in config (and not in the CURRENT slot we are editing)
        let isUsed = false;
        const currentKey = `${currentState.selectedSlot.lineId}-${currentState.selectedSlot.slotIndex}`;
        for (const [key, name] of Object.entries(currentState.orbmentConfig)) {
            if (key !== currentKey && name === orb.name) {
                isUsed = true;
                break;
            }
        }

        const item = document.createElement('div');
        item.className = 'orbment-item';
        // Add element color border hint
        item.style.borderLeft = `3px solid var(--elem-${orb.element.toLowerCase()})`;

        if (isUsed) {
            item.classList.add('disabled');
            item.style.opacity = '0.4';
            item.style.pointerEvents = 'none'; // Prevent click
            item.title = "已在其他槽位装备";
        }

        // Format attributes
        const attrStr = Object.entries(orb.attributes)
            .map(([k, v]) => `${k} x${v}`)
            .join(', ');

        item.innerHTML = `
            <span class="name">${orb.name} ${isUsed ? '(已装备)' : ''}</span>
            <span class="stats">${attrStr}</span>
        `;

        if (!isUsed) {
            item.addEventListener('click', () => selectOrbment(orb.name));
        }
        grid.appendChild(item);
    });

    // Option to clear slot
    const clearItem = document.createElement('div');
    clearItem.className = 'orbment-item';
    clearItem.textContent = "移除 / 清空";
    clearItem.style.background = "rgba(255, 50, 50, 0.2)";
    clearItem.addEventListener('click', () => selectOrbment(null));
    grid.prepend(clearItem);
}

function filterOrbments() {
    renderOrbmentList();
}

function selectOrbment(orbName) {
    if (!currentState.selectedSlot) return;

    const { lineId, slotIndex } = currentState.selectedSlot;
    const key = `${lineId}-${slotIndex}`;

    if (orbName) {
        currentState.orbmentConfig[key] = orbName;
    } else {
        delete currentState.orbmentConfig[key];
    }

    closeModal();
    renderLines(currentState.selectedChar); // Re-render to show update
    updateResults();
}

async function updateResults() {
    if (!currentState.selectedChar) return;

    // Call API
    try {
        const res = await fetch(`${API_BASE}/calculate`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                character: currentState.selectedChar,
                orbments: currentState.orbmentConfig
            })
        });

        const result = await res.json();
        renderArts(result.arts);
        // Correctly pass backend stats to the summary function
        renderAttributesSummary(result.stats);

    } catch (err) {
        console.error("Calculation error:", err);
    }
}

function renderArts(arts) {
    const container = document.getElementById('arts-list');
    container.innerHTML = '';

    if (!arts || arts.length === 0) {
        container.innerHTML = '<div class="empty-state">暂无魔法激活.</div>';
        return;
    }

    arts.forEach(art => {
        const card = document.createElement('div');
        card.className = 'art-card';
        // Map backend Chinese element to English key for CSS
        const elemMap = { '地': 'Earth', '水': 'Water', '火': 'Fire', '风': 'Wind', '时': 'Time', '空': 'Space', '幻': 'Mirage' };
        const engElem = elemMap[art.element] || 'Time';

        card.dataset.element = engElem;

        // Format source lines
        const sourceLines = art.source_lines ? art.source_lines.map(id => id === 0 ? "Line 0" : `Line ${id}`).join(', ') : 'Unknown';

        // Format requirements
        const reqs = Object.entries(art.requirements)
            .map(([elem, val]) => `${elem} x${val}`)
            .join(', ');

        card.innerHTML = `
            <div class="art-header">
                <span class="art-name">${art.name}</span>
                <span class="art-type">${art.type}</span>
            </div>
            <div class="art-desc">${art.desc}</div>
            <div class="art-meta" style="margin-top:0.5rem; font-size:0.75rem; color:rgba(255,255,255,0.5);">
                <div class="requirements">需求: ${reqs}</div>
                <div class="source">来源: ${sourceLines}</div>
            </div>
        `;
        container.appendChild(card);
    });
}

function renderAttributesSummary(stats) {
    const container = document.getElementById('attributes-summary-table');
    container.innerHTML = '';

    if (!stats || Object.keys(stats).length === 0) {
        container.innerHTML = '<div style="grid-column: 1/-1; text-align:center; padding:1rem; color:rgba(255,255,255,0.3)">暂无数据</div>';
        return;
    }

    // Elements Order
    const elements = ['Earth', 'Water', 'Fire', 'Wind', 'Time', 'Space', 'Mirage'];
    const elementLabels = { 'Earth': '地', 'Water': '水', 'Fire': '火', 'Wind': '风', 'Time': '时', 'Space': '空', 'Mirage': '幻' };

    // 1. Render Header Row
    // Spacer
    container.appendChild(document.createElement('div'));
    elements.forEach(elem => {
        const header = document.createElement('div');
        header.className = 'attr-header';
        header.textContent = elementLabels[elem];
        container.appendChild(header);
    });

    // 2. Render Rows for each Line
    // Sort keys just in case
    const lineIds = Object.keys(stats).sort();

    lineIds.forEach(lineId => {
        if (lineId === "0") return; // Skip central line display if desired.

        const lineAttrs = stats[lineId];

        // Row Label
        const label = document.createElement('div');
        label.className = 'attr-row-label';
        label.textContent = `Line ${lineId}`;
        container.appendChild(label);

        // Cells
        elements.forEach(elem => {
            const val = lineAttrs[elem] || 0;
            const cell = document.createElement('div');
            cell.className = 'attr-cell ' + elem.toLowerCase();
            if (val > 0) {
                cell.classList.add('active');
                cell.textContent = val;
            } else {
                cell.textContent = '-';
            }
            container.appendChild(cell);
        });
    });
}

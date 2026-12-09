# Expandable Deliverables + Task Table Pattern

Use this reference when a delivery plan needs parent deliverables that expand into task lists.

## Behavior Rules

- Parent table columns: `Ref`, `Deliverable`, `Priority`, `Due`, `Status`
- Parent row toggle opens a full-width task panel (`colspan` equals parent column count)
- Nested task table columns: `ID`, `Task`, `Priority`, `Due Date`, `Assignee`, `Status`
- If any task status is not `Complete` or `Done`, parent toggle arrow must be red
- If no tasks exist, or all tasks are `Complete`/`Done`, keep default arrow color

## CSS (core)

```css
.deliverable-toggle {
  width: 22px;
  height: 22px;
  border: 1px solid #C9D7E3;
  background: #EFF4F8;
  color: #1E4F74;
  border-radius: 6px;
  cursor: pointer;
  font-size: 11px;
  font-weight: 800;
  line-height: 1;
  margin-right: 0.5rem;
  vertical-align: middle;
}

.deliverable-toggle.has-incomplete {
  color: #B42318;
  border-color: #F1B7B1;
  background: #FEEDEA;
}

.task-panel { display: none; }
.task-panel.open { display: table-row; }
.task-panel > td {
  padding: 0.7rem 0.9rem;
  background: #F6F9FC;
  border-bottom: 1px solid #DCE7F0;
}

.subtasks-table {
  width: 100%;
  border-collapse: collapse;
  table-layout: fixed;
}

.subtasks-table th:nth-child(1), .subtasks-table td:nth-child(1) { width: 8%; }
.subtasks-table th:nth-child(2), .subtasks-table td:nth-child(2) { width: 53%; white-space: normal; word-break: break-word; }
.subtasks-table th:nth-child(3), .subtasks-table td:nth-child(3) { width: 8%; }
.subtasks-table th:nth-child(4), .subtasks-table td:nth-child(4) { width: 10%; }
.subtasks-table th:nth-child(5), .subtasks-table td:nth-child(5) { width: 11%; white-space: normal; }
.subtasks-table th:nth-child(6), .subtasks-table td:nth-child(6) { width: 10%; }
```

## HTML Example (parent + nested task panel)

Example structure only. Reuse this pattern when the user explicitly asks for deliverable-level task breakdowns.
Do not generate this expanded task table for every delivery plan by default.

```html
<tr class="deliverable-parent">
  <td><button class="deliverable-toggle" type="button" data-target="tasks-d3-3" aria-expanded="false">&#9656;</button>D3-3</td>
  <td>Repository structure and product-context templates for reuse on subsequent projects</td>
  <td><span class="priority-badge priority-medium">Medium</span></td>
  <td>Week 3</td>
  <td><span class="status-badge status-planned">Planned</span></td>
</tr>
<tr id="tasks-d3-3" class="task-panel">
  <td colspan="5">
    <table class="subtasks-table">
      <thead>
        <tr><th>ID</th><th>Task</th><th>Priority</th><th>Due Date</th><th>Assignee</th><th>Status</th></tr>
      </thead>
      <tbody>
        <tr>
          <td>D3-3-T1</td>
          <td>Understand repo context and design.</td>
          <td><span class="priority-badge priority-high">High</span></td>
          <td>Mid W1</td>
          <td>Simon H.</td>
          <td><span class="status-badge status-planned">Planned</span></td>
        </tr>
      </tbody>
    </table>
  </td>
</tr>
```

## JS (toggle + arrow state)

Include this script only when expandable deliverables are requested.
For non-expandable plans, omit toggle buttons and this script.

```html
<script>
  (function () {
    function panelHasIncompleteTasks(panel) {
      if (!panel) return false;
      var rows = panel.querySelectorAll('.subtasks-table tbody tr');
      if (!rows.length) return false;

      var hasTaskRows = false;
      var hasIncomplete = false;

      rows.forEach(function (row) {
        if (row.querySelector('.subtasks-empty')) return;
        hasTaskRows = true;
        var statusCell = row.children[5];
        var statusText = statusCell ? statusCell.textContent.trim().toLowerCase() : '';
        if (statusText !== 'complete' && statusText !== 'done') hasIncomplete = true;
      });

      return hasTaskRows && hasIncomplete;
    }

    var toggles = document.querySelectorAll('.deliverable-toggle');
    toggles.forEach(function (btn) {
      var panel = document.getElementById(btn.getAttribute('data-target'));
      if (panelHasIncompleteTasks(panel)) btn.classList.add('has-incomplete');

      btn.addEventListener('click', function () {
        if (!panel) return;
        var isOpen = panel.classList.toggle('open');
        btn.innerHTML = isOpen ? '&#9662;' : '&#9656;';
        btn.setAttribute('aria-expanded', isOpen ? 'true' : 'false');
      });
    });
  })();
</script>
```
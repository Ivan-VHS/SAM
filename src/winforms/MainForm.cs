using System.Drawing;
using System.Text.Json;
using System.Text.Json.Serialization;
using System.Windows.Forms;
using Sam.Policy;

namespace Sam.ControlRoom;

internal sealed class MainForm : Form
{
    private static readonly JsonSerializerOptions JsonOptions = new()
    {
        PropertyNameCaseInsensitive = true,
        WriteIndented = true
    };

    private readonly DataGridView _grid = new();
    private readonly ComboBox _filter = new();
    private readonly Label _total = new();
    private readonly Label _eligible = new();
    private readonly Label _blocked = new();
    private readonly Label _status = new();
    private readonly ToolStripStatusLabel _statusText = new();
    private List<QueueRecord> _records = CreateFixtures();
    private List<(QueueRecord Record, GateDecision Decision)> _evaluation = [];

    public MainForm()
    {
        Text = "SAM — Merge Control Room";
        StartPosition = FormStartPosition.CenterScreen;
        MinimumSize = new Size(1050, 650);
        ClientSize = new Size(1380, 820);
        BackColor = Color.FromArgb(12, 13, 15);
        ForeColor = Color.FromArgb(238, 240, 243);
        Font = new Font("Segoe UI", 9F);

        BuildLayout();
        EvaluateRecords();
    }

    private void BuildLayout()
    {
        var root = new TableLayoutPanel
        {
            Dock = DockStyle.Fill,
            ColumnCount = 1,
            RowCount = 4,
            BackColor = BackColor,
            Padding = new Padding(18)
        };
        root.RowStyles.Add(new RowStyle(SizeType.Absolute, 72));
        root.RowStyles.Add(new RowStyle(SizeType.Absolute, 112));
        root.RowStyles.Add(new RowStyle(SizeType.Percent, 100));
        root.RowStyles.Add(new RowStyle(SizeType.Absolute, 30));
        Controls.Add(root);

        var header = new Panel { Dock = DockStyle.Fill };
        var brand = new Label
        {
            Text = "SAM  /  MERGE CONTROL ROOM",
            AutoSize = true,
            Font = new Font("Segoe UI Semibold", 17F, FontStyle.Bold),
            ForeColor = Color.FromArgb(246, 230, 120),
            Location = new Point(0, 4)
        };
        header.Controls.Add(brand);

        var boundary = new Label
        {
            Text = "LOCAL FIXTURES  ·  POLICY EVALUATION ONLY  ·  NO GITHUB WRITE",
            AutoSize = true,
            ForeColor = Color.FromArgb(169, 176, 185),
            Location = new Point(2, 39)
        };
        header.Controls.Add(boundary);

        var actions = new FlowLayoutPanel
        {
            Dock = DockStyle.Right,
            Width = 670,
            FlowDirection = FlowDirection.LeftToRight,
            WrapContents = false,
            Padding = new Padding(0, 10, 0, 0),
            BackColor = BackColor
        };
        actions.Controls.Add(CreateButton("Import JSON", ImportRecords));
        actions.Controls.Add(CreateButton("Evaluate", EvaluateRecords, primary: true));
        actions.Controls.Add(CreateButton("Export audit", ExportAudit));
        actions.Controls.Add(CreateButton("Reset fixtures", ResetFixtures));
        header.Controls.Add(actions);
        root.Controls.Add(header, 0, 0);

        var metrics = new TableLayoutPanel
        {
            Dock = DockStyle.Fill,
            ColumnCount = 3,
            RowCount = 1,
            BackColor = BackColor
        };
        for (var column = 0; column < 3; column++)
            metrics.ColumnStyles.Add(new ColumnStyle(SizeType.Percent, 33.333F));
        metrics.Controls.Add(CreateMetric("QUEUE RECORDS", _total, Color.FromArgb(234, 234, 234)), 0, 0);
        metrics.Controls.Add(CreateMetric("ELIGIBLE", _eligible, Color.FromArgb(135, 211, 165)), 1, 0);
        metrics.Controls.Add(CreateMetric("BLOCKED", _blocked, Color.FromArgb(236, 132, 132)), 2, 0);
        root.Controls.Add(metrics, 0, 1);

        var body = new TableLayoutPanel
        {
            Dock = DockStyle.Fill,
            ColumnCount = 2,
            RowCount = 1,
            BackColor = BackColor
        };
        body.ColumnStyles.Add(new ColumnStyle(SizeType.Percent, 76F));
        body.ColumnStyles.Add(new ColumnStyle(SizeType.Percent, 24F));

        var queue = new Panel
        {
            Dock = DockStyle.Fill,
            BackColor = Color.FromArgb(20, 22, 25),
            Padding = new Padding(14)
        };
        var queueHeader = new Panel { Dock = DockStyle.Top, Height = 48 };
        var queueTitle = new Label
        {
            Text = "Pull request eligibility",
            AutoSize = true,
            Font = new Font("Segoe UI Semibold", 13F, FontStyle.Bold),
            ForeColor = Color.White,
            Location = new Point(0, 4)
        };
        queueHeader.Controls.Add(queueTitle);

        _filter.DropDownStyle = ComboBoxStyle.DropDownList;
        _filter.Items.AddRange(["All records", "Eligible", "Blocked"]);
        _filter.SelectedIndex = 0;
        _filter.Width = 150;
        _filter.Dock = DockStyle.Right;
        _filter.SelectedIndexChanged += (_, _) => RenderGrid();
        queueHeader.Controls.Add(_filter);
        queue.Controls.Add(queueHeader);

        ConfigureGrid();
        _grid.Dock = DockStyle.Fill;
        queue.Controls.Add(_grid);
        body.Controls.Add(queue, 0, 0);

        var inspector = new Panel
        {
            Dock = DockStyle.Fill,
            BackColor = Color.FromArgb(20, 22, 25),
            Padding = new Padding(16)
        };
        var inspectorTitle = new Label
        {
            Text = "Eligibility contract",
            Dock = DockStyle.Top,
            Height = 38,
            Font = new Font("Segoe UI Semibold", 13F, FontStyle.Bold),
            ForeColor = Color.White
        };
        inspector.Controls.Add(inspectorTitle);

        var contract = new Label
        {
            Dock = DockStyle.Top,
            Height = 260,
            ForeColor = Color.FromArgb(190, 197, 205),
            Text =
                "FAIL-CLOSED\r\n\r\n" +
                "01  PR is open and ready for review\r\n" +
                "02  Required checks exist and are green\r\n" +
                "03  Approval threshold is met\r\n" +
                "04  All review threads are resolved\r\n" +
                "05  Auto-merge intent is explicit\r\n" +
                "06  No blocking policy labels\r\n" +
                "07  Conventional Commit title is valid\r\n\r\n" +
                "The UI never merges a PR. GitHub branch protection and required checks remain authoritative.",
            Font = new Font("Segoe UI", 9F),
            AutoSize = false
        };
        inspector.Controls.Add(contract);

        _status.Dock = DockStyle.Top;
        _status.Height = 120;
        _status.ForeColor = Color.FromArgb(246, 230, 120);
        _status.Text = "Policy engine ready.";
        inspector.Controls.Add(_status);
        body.Controls.Add(inspector, 1, 0);
        root.Controls.Add(body, 0, 2);

        var footer = new StatusStrip
        {
            Dock = DockStyle.Fill,
            BackColor = Color.FromArgb(20, 22, 25),
            SizingGrip = false
        };
        _statusText.Text = "Offline mode. Import a JSON fixture to evaluate a local queue.";
        footer.Items.Add(_statusText);
        root.Controls.Add(footer, 0, 3);
    }

    private static Button CreateButton(string text, Action action, bool primary = false)
    {
        var button = new Button
        {
            Text = text,
            AutoSize = true,
            Height = 34,
            FlatStyle = FlatStyle.Flat,
            BackColor = primary ? Color.FromArgb(231, 216, 100) : Color.FromArgb(38, 42, 48),
            ForeColor = primary ? Color.FromArgb(20, 21, 22) : Color.FromArgb(235, 238, 242),
            Margin = new Padding(4, 0, 4, 0),
            Padding = new Padding(12, 3, 12, 3),
            Cursor = Cursors.Hand
        };
        button.FlatAppearance.BorderColor = Color.FromArgb(65, 70, 78);
        button.Click += (_, _) => action();
        return button;
    }

    private static Control CreateMetric(string title, Label value, Color valueColor)
    {
        var panel = new Panel
        {
            Dock = DockStyle.Fill,
            BackColor = Color.FromArgb(20, 22, 25),
            Margin = new Padding(0, 0, 10, 8),
            Padding = new Padding(14)
        };
        panel.Controls.Add(new Label
        {
            Text = title,
            AutoSize = true,
            ForeColor = Color.FromArgb(163, 171, 181),
            Location = new Point(0, 0)
        });
        value.Text = "—";
        value.AutoSize = true;
        value.Font = new Font("Segoe UI Semibold", 24F, FontStyle.Bold);
        value.ForeColor = valueColor;
        value.Location = new Point(0, 26);
        panel.Controls.Add(value);
        return panel;
    }

    private void ConfigureGrid()
    {
        _grid.BackgroundColor = Color.FromArgb(20, 22, 25);
        _grid.BorderStyle = BorderStyle.None;
        _grid.GridColor = Color.FromArgb(47, 51, 57);
        _grid.RowHeadersVisible = false;
        _grid.ReadOnly = true;
        _grid.AllowUserToAddRows = false;
        _grid.AllowUserToDeleteRows = false;
        _grid.AllowUserToResizeRows = false;
        _grid.MultiSelect = false;
        _grid.SelectionMode = DataGridViewSelectionMode.FullRowSelect;
        _grid.AutoSizeColumnsMode = DataGridViewAutoSizeColumnsMode.Fill;
        _grid.EnableHeadersVisualStyles = false;
        _grid.ColumnHeadersDefaultCellStyle.BackColor = Color.FromArgb(33, 36, 41);
        _grid.ColumnHeadersDefaultCellStyle.ForeColor = Color.FromArgb(210, 215, 222);
        _grid.ColumnHeadersDefaultCellStyle.SelectionBackColor = Color.FromArgb(33, 36, 41);
        _grid.DefaultCellStyle.BackColor = Color.FromArgb(20, 22, 25);
        _grid.DefaultCellStyle.ForeColor = Color.FromArgb(235, 238, 242);
        _grid.DefaultCellStyle.SelectionBackColor = Color.FromArgb(54, 58, 65);
        _grid.DefaultCellStyle.SelectionForeColor = Color.White;
        _grid.RowTemplate.Height = 38;
        _grid.Columns.Add("repository", "REPOSITORY");
        _grid.Columns.Add("request", "REQUEST");
        _grid.Columns.Add("checks", "CI");
        _grid.Columns.Add("approval", "APPROVAL");
        _grid.Columns.Add("threads", "THREADS");
        _grid.Columns.Add("risk", "RISK");
        _grid.Columns.Add("decision", "POLICY DECISION");
    }

    private void ImportRecords()
    {
        using var dialog = new OpenFileDialog
        {
            Title = "Import SAM queue fixtures",
            Filter = "JSON files (*.json)|*.json|All files (*.*)|*.*",
            CheckFileExists = true,
            Multiselect = false
        };
        if (dialog.ShowDialog(this) != DialogResult.OK) return;

        try
        {
            var json = File.ReadAllText(dialog.FileName);
            var imported = JsonSerializer.Deserialize<List<QueueRecord>>(json, JsonOptions)
                ?? throw new InvalidDataException("The JSON file did not contain a record array.");
            if (imported.Count is < 1 or > 1000)
                throw new InvalidDataException("Import must contain between 1 and 1000 records.");
            if (imported.Any(record => string.IsNullOrWhiteSpace(record.Id) ||
                                       string.IsNullOrWhiteSpace(record.Repository) ||
                                       string.IsNullOrWhiteSpace(record.Title) ||
                                       record.Labels is null || record.ChangedPaths is null))
                throw new InvalidDataException("Each record needs an id, repository and title.");

            _records = imported;
            EvaluateRecords();
            _statusText.Text = $"Imported {_records.Count} local records from {Path.GetFileName(dialog.FileName)}.";
        }
        catch (Exception error) when (error is IOException or UnauthorizedAccessException or JsonException or InvalidDataException)
        {
            MessageBox.Show(this, error.Message, "Import failed", MessageBoxButtons.OK, MessageBoxIcon.Error);
        }
    }

    private void ExportAudit()
    {
        if (_evaluation.Count == 0) EvaluateRecords();
        using var dialog = new SaveFileDialog
        {
            Title = "Export SAM policy audit",
            Filter = "JSON audit (*.json)|*.json",
            FileName = "sam-policy-audit.json",
            AddExtension = true
        };
        if (dialog.ShowDialog(this) != DialogResult.OK) return;

        var report = new
        {
            schema = "sam.native-policy-audit.v1",
            generatedAtUtc = DateTimeOffset.UtcNow,
            mode = "local-fixtures-only",
            githubWritePerformed = false,
            records = _evaluation.Select(item => new
            {
                item.Record.Id,
                item.Record.Repository,
                item.Record.Number,
                item.Record.Title,
                eligible = item.Decision.Allowed,
                reason = item.Decision.Reason,
                risk = item.Decision.Risk.ToString()
            }).ToArray()
        };

        try
        {
            File.WriteAllText(dialog.FileName, JsonSerializer.Serialize(report, JsonOptions));
            _statusText.Text = $"Audit exported: {Path.GetFileName(dialog.FileName)}";
        }
        catch (Exception error) when (error is IOException or UnauthorizedAccessException)
        {
            MessageBox.Show(this, error.Message, "Export failed", MessageBoxButtons.OK, MessageBoxIcon.Error);
        }
    }

    private void ResetFixtures()
    {
        _records = CreateFixtures();
        EvaluateRecords();
        _statusText.Text = "Example fixtures restored.";
    }

    private void EvaluateRecords()
    {
        _evaluation = _records.Select(record =>
        {
            var state = !record.Open ? PrState.Closed : record.Draft ? PrState.Draft : PrState.OpenReview;
            var context = new PullRequestContext(
                record.Id,
                state,
                record.Title,
                record.ChecksPresent,
                record.CiGreen,
                record.Approvals,
                record.RequiredApprovals,
                record.ThreadsResolved,
                record.AutoMergeIntent,
                record.Labels,
                record.ChangedPaths);
            return (record, MergeQueueGate.EvaluateCanQueue(context));
        }).ToList();

        _total.Text = _records.Count.ToString();
        _eligible.Text = _evaluation.Count(item => item.Decision.Allowed).ToString();
        _blocked.Text = _evaluation.Count(item => !item.Decision.Allowed).ToString();
        var passing = _evaluation.Count(item => item.Decision.Allowed);
        _status.Text = $"{passing} eligible / {_evaluation.Count - passing} blocked. No merge operation is available in this application.";
        RenderGrid();
    }

    private void RenderGrid()
    {
        var selected = _filter.SelectedItem?.ToString() ?? "All records";
        var rows = _evaluation.Where(item => selected switch
        {
            "Eligible" => item.Decision.Allowed,
            "Blocked" => !item.Decision.Allowed,
            _ => true
        }).ToList();

        _grid.Rows.Clear();
        foreach (var item in rows)
        {
            var checks = !item.Record.ChecksPresent ? "MISSING" : item.Record.CiGreen ? "GREEN" : "RED / PENDING";
            var approvals = $"{item.Record.Approvals} / {Math.Max(1, item.Record.RequiredApprovals)}";
            var threads = item.Record.ThreadsResolved ? "RESOLVED" : "OPEN";
            var rowIndex = _grid.Rows.Add(
                item.Record.Repository,
                $"#{item.Record.Number} · {item.Record.Title}",
                checks,
                approvals,
                threads,
                item.Decision.Risk.ToString(),
                item.Decision.Allowed ? "ELIGIBLE" : item.Decision.Reason);
            var row = _grid.Rows[rowIndex];
            row.DefaultCellStyle.ForeColor = item.Decision.Allowed
                ? Color.FromArgb(142, 214, 171)
                : Color.FromArgb(238, 148, 148);
            row.Cells[1].ToolTipText = item.Record.Id;
            row.Cells[6].ToolTipText = item.Decision.Reason;
        }
    }

    private static List<QueueRecord> CreateFixtures() =>
    [
        new() { Id = "SAM-PR-142", Repository = "Reaper", Number = 142, Title = "feat: typed diagnostics extension", Open = true, ChecksPresent = true, CiGreen = true, Approvals = 1, RequiredApprovals = 1, ThreadsResolved = true, AutoMergeIntent = true },
        new() { Id = "DAK-PR-088", Repository = "DAK", Number = 88, Title = "fix: boot image bounds", Open = true, ChecksPresent = true, CiGreen = true, Approvals = 0, RequiredApprovals = 1, ThreadsResolved = true, AutoMergeIntent = true },
        new() { Id = "VENTU-PR-063", Repository = "VentuSample", Number = 63, Title = "feat(audio): render queue", Open = true, ChecksPresent = true, CiGreen = false, Approvals = 1, RequiredApprovals = 1, ThreadsResolved = true, AutoMergeIntent = true },
        new() { Id = "PYT-PR-207", Repository = "Pytyliki", Number = 207, Title = "perf: memory probe bounds", Open = true, ChecksPresent = true, CiGreen = true, Approvals = 2, RequiredApprovals = 1, ThreadsResolved = true, AutoMergeIntent = true },
        new() { Id = "OPL-PR-039", Repository = "OPlague", Number = 39, Title = "chore: driver catalog refresh", Open = true, ChecksPresent = true, CiGreen = true, Approvals = 1, RequiredApprovals = 1, ThreadsResolved = true, AutoMergeIntent = true, Labels = ["security-review-pending"] }
    ];

    private sealed class QueueRecord
    {
        public QueueRecord() { }

        public string Id { get; set; } = "";
        public string Repository { get; set; } = "";
        public int Number { get; set; }
        public string Title { get; set; } = "";
        public bool Open { get; set; }
        public bool Draft { get; set; }
        public bool ChecksPresent { get; set; }
        public bool CiGreen { get; set; }
        public int Approvals { get; set; }
        public int RequiredApprovals { get; set; } = 1;
        public bool ThreadsResolved { get; set; }
        public bool AutoMergeIntent { get; set; }
        public List<string> Labels { get; set; } = [];
        public List<string> ChangedPaths { get; set; } = [];
    }
}

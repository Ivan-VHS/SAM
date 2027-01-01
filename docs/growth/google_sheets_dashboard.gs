/**
 * Growth measurement workbook.
 * Paste into Extensions > Apps Script in a Google Sheet, then run setupGrowthWorkbook().
 * Uses only the active spreadsheet; no API keys, pixels or external data transfer.
 */
function onOpen() {
  SpreadsheetApp.getUi().createMenu("Growth")
    .addItem("Create / verify workbook", "setupGrowthWorkbook")
    .addToUi();
}

function setupGrowthWorkbook() {
  const spreadsheet = SpreadsheetApp.getActive();
  const schemas = {
    Campaigns: ["Date","Channel","Campaign","UTM Source","UTM Medium","UTM Campaign","Landing URL","Spend","Impressions","Clicks","Sessions","Leads","Qualified Leads","New Customers","Attributed Revenue","Gross Profit","CTR","Session / Click","Lead Rate","CAC","ROAS","ROI"],
    CRM: ["Lead ID (pseudonymous)","Created At","Channel","Campaign","Landing Page","Consent Status","Lifecycle Stage","Qualified At","Owner","Next Action Date","Attributed Revenue","Gross Profit","Outcome Notes"],
    Reputation: ["Date","Platform","Public URL","Rating / Sentiment","Topic","Response Owner","Response Due","Response Status","Outcome"],
    Content: ["Published At","Channel","Format","Topic","Public URL","UTM Campaign","Reach","Engagements","Clicks","Leads","Engagement Rate","CTR"]
  };
  Object.keys(schemas).forEach(function(name) {
    const sheet = ensureSheet_(spreadsheet, name, schemas[name]);
    sheet.setFrozenRows(1);
    if (!sheet.getFilter() && sheet.getLastRow() > 1) {
      sheet.getRange(1,1,sheet.getLastRow(),schemas[name].length).createFilter();
    }
  });
  applyCampaignFormulas_(spreadsheet.getSheetByName("Campaigns"));
  applyContentFormulas_(spreadsheet.getSheetByName("Content"));
  applyDashboard_(spreadsheet);
  SpreadsheetApp.getUi().alert("Growth workbook is ready. Add real data to calculate ROI, ROAS, CAC and content performance.");
}

function ensureSheet_(spreadsheet, name, headers) {
  let sheet = spreadsheet.getSheetByName(name);
  if (!sheet) sheet = spreadsheet.insertSheet(name);
  if (sheet.getLastRow() === 0) {
    sheet.getRange(1,1,1,headers.length).setValues([headers]);
  } else {
    const existing = sheet.getRange(1,1,1,headers.length).getDisplayValues()[0];
    if (!headers.every((header,index) => existing[index] === header)) {
      throw new Error("The " + name + " header differs from the expected schema. Existing data was not changed.");
    }
  }
  sheet.getRange(1,1,1,headers.length).setFontWeight("bold");
  sheet.autoResizeColumns(1,headers.length);
  return sheet;
}

function applyCampaignFormulas_(sheet) {
  const formulas = {
    Q2: '=ARRAYFORMULA(IF(A2:A="","",IFERROR(J2:J/I2:I,0)))',
    R2: '=ARRAYFORMULA(IF(A2:A="","",IFERROR(K2:K/J2:J,0)))',
    S2: '=ARRAYFORMULA(IF(A2:A="","",IFERROR(L2:L/K2:K,0)))',
    T2: '=ARRAYFORMULA(IF(A2:A="","",IFERROR(H2:H/N2:N,0)))',
    U2: '=ARRAYFORMULA(IF(A2:A="","",IFERROR(O2:O/H2:H,0)))',
    V2: '=ARRAYFORMULA(IF(A2:A="","",IFERROR((P2:P-H2:H)/H2:H,0)))'
  };
  Object.keys(formulas).forEach(cell => {
    const range = sheet.getRange(cell);
    if (!range.getFormula()) range.setFormula(formulas[cell]);
  });
  sheet.getRange("H2:H").setNumberFormat("#,##0.00");
  sheet.getRange("O2:P").setNumberFormat("#,##0.00");
  sheet.getRange("Q2:S").setNumberFormat("0.00%");
  sheet.getRange("T2:T").setNumberFormat("#,##0.00");
  sheet.getRange("U2:U").setNumberFormat("0.00x");
  sheet.getRange("V2:V").setNumberFormat("0.00%");
}

function applyContentFormulas_(sheet) {
  const formulas = {
    K2: '=ARRAYFORMULA(IF(A2:A="","",IFERROR(H2:H/G2:G,0)))',
    L2: '=ARRAYFORMULA(IF(A2:A="","",IFERROR(I2:I/G2:G,0)))'
  };
  Object.keys(formulas).forEach(cell => {
    const range = sheet.getRange(cell);
    if (!range.getFormula()) range.setFormula(formulas[cell]);
  });
  sheet.getRange("K2:L").setNumberFormat("0.00%");
}

function applyDashboard_(spreadsheet) {
  const sheet = spreadsheet.getSheetByName("Dashboard") || spreadsheet.insertSheet("Dashboard");
  if (sheet.getLastRow() === 0) {
    sheet.getRange(1,1,1,2).setValues([[spreadsheet.getName() + " — growth dashboard","v1.0"]]);
    sheet.getRange(3,1,10,2).setValues([
      ["Metric","Value"],
      ["Marketing spend","=SUM(Campaigns!H2:H)"],
      ["Attributed revenue","=SUM(Campaigns!O2:O)"],
      ["Attributed gross profit","=SUM(Campaigns!P2:P)"],
      ["ROI","=IFERROR((SUM(Campaigns!P2:P)-SUM(Campaigns!H2:H))/SUM(Campaigns!H2:H),0)"],
      ["ROAS","=IFERROR(SUM(Campaigns!O2:O)/SUM(Campaigns!H2:H),0)"],
      ["Leads","=SUM(Campaigns!L2:L)"],
      ["Qualified leads","=SUM(Campaigns!M2:M)"],
      ["New customers","=SUM(Campaigns!N2:N)"],
      ["Customer acquisition cost","=IFERROR(SUM(Campaigns!H2:H)/SUM(Campaigns!N2:N),0)"]
    ]);
    sheet.getRange("A3:B3").setFontWeight("bold");
    sheet.getRange("B4:B6").setNumberFormat("#,##0.00");
    sheet.getRange("B7").setNumberFormat("0.00%");
    sheet.getRange("B8").setNumberFormat("0.00x");
    sheet.getRange("B12").setNumberFormat("#,##0.00");
    sheet.setFrozenRows(3);
    sheet.autoResizeColumns(1,2);
  }
}

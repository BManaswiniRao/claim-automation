/**
 * SBM Claims & Reports: storage helper for the admin's Google Drive.
 *
 * It keeps:
 *   - a Drive folder "SBM Claims & Reports" with
 *       "Student uploads/<code - event>/"  (certificates sent by students)
 *       "Records/<year>/<date type - title>/"  (every generated claim and report)
 *   - a Google Sheet "SBM Claims & Reports - Register" in that folder with tabs
 *       Register (one row per saved claim/report, with a link), Events, Submissions.
 *
 * Setup (see HOW TO START.md): paste this file into a new project at script.google.com,
 * run "setup" once, then Deploy > New deployment > Web app, Execute as: Me, Who has access: Anyone.
 * Only requests carrying the secret token (shown by setup) are accepted.
 */

var ROOT_NAME = 'SBM Claims & Reports';
var SHEET_NAME = 'SBM Claims & Reports - Register';
var TABS = {
  Register: ['Saved on', 'Type', 'Title', 'Date(s)', 'Count', 'Folder'],
  Events: ['Code', 'Name', 'Type', 'Dates', 'Created', 'Open'],
  Submissions: ['Code', 'Submitted', 'Reg No', 'Name', 'Class', 'Details', 'Files']
};

/** Run this once from the editor. It makes the folder and sheet and shows the secret token. */
function setup() {
  var props = PropertiesService.getScriptProperties();
  if (!props.getProperty('TOKEN')) {
    props.setProperty('TOKEN', Utilities.getUuid().replace(/-/g, '') + Utilities.getUuid().replace(/-/g, ''));
  }
  root_();
  sheet_();
  Logger.log('Setup done. Folder and sheet are in your Google Drive under "' + ROOT_NAME + '".');
  Logger.log('STORAGE_TOKEN = "' + props.getProperty('TOKEN') + '"');
}

function doPost(e) {
  try {
    var req = JSON.parse(e.postData.contents);
    var token = PropertiesService.getScriptProperties().getProperty('TOKEN');
    if (!token || req.token !== token) return reply_({ok: false, error: 'wrong token'});
    var fn = ACTIONS[req.action];
    if (!fn) return reply_({ok: false, error: 'unknown action'});
    return reply_({ok: true, result: fn(req)});
  } catch (err) {
    return reply_({ok: false, error: String(err)});
  }
}

function doGet() {
  return ContentService.createTextOutput('SBM Claims & Reports storage is running.');
}

var ACTIONS = {
  create_event: function (r) {
    var ev = r.event;
    tab_('Events').appendRow([ev.code, ev.name, ev.type, JSON.stringify(ev.dates), ev.created, 'yes']);
    return true;
  },
  list_events: function () {
    return rows_('Events').map(eventFromRow_);
  },
  get_event: function (r) {
    var found = rows_('Events').filter(function (x) { return x.Code === r.code; });
    return found.length ? eventFromRow_(found[0]) : null;
  },
  set_event_open: function (r) {
    var sh = tab_('Events'), values = sh.getDataRange().getValues();
    for (var i = 1; i < values.length; i++) {
      if (String(values[i][0]) === r.code) sh.getRange(i + 1, 6).setValue(r.open ? 'yes' : 'no');
    }
    return true;
  },
  add_submission: function (r) {
    var s = r.submission;
    var ev = ACTIONS.get_event({code: r.code});
    var folder = child_(child_(root_(), 'Student uploads'), r.code + ' - ' + (ev ? ev.name : ''));
    var refs = (r.files || []).map(function (f) {
      var blob = Utilities.newBlob(Utilities.base64Decode(f.b64), f.mime, s.reg_no + ' ' + f.name);
      var file = folder.createFile(blob);
      return {id: file.getId(), name: f.name};
    });
    var details = {entries: s.entries, physical: s.physical, with_claims: s.with_claims};
    tab_('Submissions').appendRow([r.code, s.submitted, s.reg_no, s.name, s['class'],
                                   JSON.stringify(details), JSON.stringify(refs)]);
    return true;
  },
  list_submissions: function (r) {
    return rows_('Submissions').filter(function (x) { return x.Code === r.code; }).map(function (x) {
      var d = JSON.parse(x.Details || '{}');
      return {submitted: x.Submitted, reg_no: x['Reg No'], name: x.Name, 'class': x.Class,
              entries: d.entries, physical: d.physical, with_claims: d.with_claims,
              files: JSON.parse(x.Files || '[]')};
    });
  },
  get_file: function (r) {
    var file = DriveApp.getFileById(r.id);
    if (!isInside_(file, root_())) throw new Error('file is not in the app folder');
    return {name: file.getName(), b64: Utilities.base64Encode(file.getBlob().getBytes())};
  },
  start_record: function (r) {
    var year = child_(child_(root_(), 'Records'), r.year);
    var folder = year.createFolder(r.folder_name);
    tab_('Register').appendRow([r.saved, r.kind, r.title, r.dates, r.count, folder.getUrl()]);
    return {id: folder.getId(), url: folder.getUrl()};
  },
  add_record_file: function (r) {
    var folder = DriveApp.getFolderById(r.folder_id);
    folder.createFile(Utilities.newBlob(Utilities.base64Decode(r.b64), r.mime, r.name));
    return true;
  },
  list_register: function () {
    return rows_('Register');
  }
};

// ---------- helpers ----------

function reply_(obj) {
  return ContentService.createTextOutput(JSON.stringify(obj)).setMimeType(ContentService.MimeType.JSON);
}

function root_() {
  var props = PropertiesService.getScriptProperties();
  var id = props.getProperty('ROOT_ID');
  if (id) return DriveApp.getFolderById(id);
  var folder = DriveApp.createFolder(ROOT_NAME);
  props.setProperty('ROOT_ID', folder.getId());
  return folder;
}

function child_(parent, name) {
  var it = parent.getFoldersByName(name);
  return it.hasNext() ? it.next() : parent.createFolder(name);
}

function isInside_(file, root) {
  var seen = 0, stack = [];
  var parents = file.getParents();
  while (parents.hasNext()) stack.push(parents.next());
  while (stack.length && seen < 50) {
    var f = stack.pop(); seen++;
    if (f.getId() === root.getId()) return true;
    var up = f.getParents();
    while (up.hasNext()) stack.push(up.next());
  }
  return false;
}

function sheet_() {
  var props = PropertiesService.getScriptProperties();
  var id = props.getProperty('SHEET_ID');
  if (id) return SpreadsheetApp.openById(id);
  var ss = SpreadsheetApp.create(SHEET_NAME);
  DriveApp.getFileById(ss.getId()).moveTo(root_());
  Object.keys(TABS).forEach(function (name, i) {
    var sh = i === 0 ? ss.getSheets()[0].setName(name) : ss.insertSheet(name);
    sh.getRange('A:Z').setNumberFormat('@');          // keep everything as plain text
    sh.appendRow(TABS[name]);
    sh.getRange(1, 1, 1, TABS[name].length).setFontWeight('bold');
    sh.setFrozenRows(1);
  });
  props.setProperty('SHEET_ID', ss.getId());
  return ss;
}

function tab_(name) {
  return sheet_().getSheetByName(name);
}

function rows_(name) {
  var values = tab_(name).getDataRange().getValues();
  var head = values[0];
  return values.slice(1).map(function (row) {
    var o = {};
    head.forEach(function (h, i) { o[h] = String(row[i]); });
    return o;
  });
}

function eventFromRow_(x) {
  return {code: x.Code, name: x.Name, type: x.Type, dates: JSON.parse(x.Dates || '[]'),
          created: x.Created, open: x.Open === 'yes'};
}

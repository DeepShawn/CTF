import {
  basicSetup, Decoration, EditorState, EditorView, HighlightStyle, Prec, StateEffect, StateField,
  indentUnit, indentWithTab, keymap, openSearchPanel, python, redo, syntaxHighlighting, tags, undo
} from './vendor/codemirror.js';

const highlight = StateEffect.define();
const markedLine = StateField.define({
  create: () => Decoration.none,
  update(value, tr) {
    if (tr.docChanged) return Decoration.none;
    for (const e of tr.effects) {
      if (!e.is(highlight)) continue;
      if (e.value == null) return Decoration.none;
      const {pos, error} = e.value;
      return Decoration.set([Decoration.line({class: error ? 'py-error-line' : 'py-step-line'}).range(pos)]);
    }
    return value;
  },
  provide: field => EditorView.decorations.from(field),
});

const syntax = HighlightStyle.define([
  {tag: [tags.keyword, tags.modifier], color: '#c3acfe'},
  {tag: [tags.string, tags.regexp], color: '#9febc5'},
  {tag: [tags.number, tags.bool, tags.null], color: '#ffca83'},
  {tag: [tags.function(tags.variableName), tags.standard(tags.variableName)], color: '#85d9ff'},
  {tag: [tags.className, tags.typeName], color: '#ffd687'},
  {tag: tags.operator, color: '#8dccff'},
  {tag: tags.comment, color: '#90abb8', fontStyle: 'italic'},
  {tag: tags.invalid, textDecoration: 'underline wavy #ff9988'},
]);

const language = EditorState.phrases.of({
  'Find': '查找', 'Replace': '替换', 'replace': '替换', 'replace all': '全部替换',
  'next': '下一个', 'previous': '上一个', 'all': '全部', 'match case': '区分大小写',
  'regexp': '正则', 'by word': '整词', 'close': '关闭', 'Go to line': '跳到行', 'go': '跳转',
});

export function pythonEditor(parent, actions) {
  const command = (key, handler) => ({key, run() { handler(); return true; }});
  const extensions = [
    basicSetup, language, python(), indentUnit.of('    '), EditorState.tabSize.of(4),
    EditorView.lineWrapping, markedLine,
    syntaxHighlighting(syntax), EditorView.theme({}, {dark: true}),
    EditorView.contentAttributes.of({'aria-label': 'Python 代码编辑器', spellcheck: 'false', autocapitalize: 'off'}),
    Prec.highest(keymap.of([
      command('Mod-Enter', actions.run), command('Mod-s', actions.save),
      command('Shift-Enter', actions.send), indentWithTab,
    ])),
    EditorView.updateListener.of(update => {
      if (update.docChanged) actions.change(update.state.doc.toString());
      if (update.selectionSet || update.docChanged) cursor(update.state);
    }),
  ];
  function cursor(state) {
    const head = state.selection.main.head;
    const line = state.doc.lineAt(head);
    actions.cursor(line.number, head - line.from + 1);
  }
  const makeState = doc => EditorState.create({doc, extensions});
  const view = new EditorView({parent, state: makeState('')});
  const cache = new Map();
  let active;
  return {
    open(name, text) {
      if (active) cache.set(active, view.state);
      active = name;
      view.setState(cache.get(name) || makeState(text));
      view.dispatch({effects: highlight.of(null)});
      cursor(view.state);
    },
    forget(name) {
      cache.delete(name);
      if (active === name) active = null;
    },
    mark(number, error = false) {
      if (!number || number > view.state.doc.lines) {
        view.dispatch({effects: highlight.of(null)});
        return;
      }
      const pos = view.state.doc.line(number).from;
      view.dispatch({effects: highlight.of({pos, error})});
      // Scroll only the editor, never the enclosing page or a scrollable dock.
      view.requestMeasure({
        read(editor) {
          const line = editor.lineBlockAt(pos);
          const {scrollTop, clientHeight} = editor.scrollDOM;
          if (line.top < scrollTop || line.bottom + 16 > scrollTop + clientHeight) {
            return Math.max(0, line.top - clientHeight / 2);
          }
        },
        write(top, editor) { if (top != null) editor.scrollDOM.scrollTop = top; },
      });
    },
    selection() {
      const {from, to} = view.state.selection.main;
      return from !== to ? view.state.sliceDoc(from, to) : view.state.doc.lineAt(from).text;
    },
    search: () => openSearchPanel(view),
    undo: () => undo(view),
    redo: () => redo(view),
    focus: () => view.focus(),
    destroy: () => view.destroy(),
  };
}

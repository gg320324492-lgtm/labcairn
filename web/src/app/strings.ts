/**
 * The interface's own words, in Chinese.
 *
 * **Why the words are here and not beside the markup.** Three reasons, and
 * each is a rule this tree already holds rather than a preference. The
 * vocabulary is one list (`docs/design/ui-spec-2026-12-05.md` §8), so a
 * reader checking a label against it opens one file. The English second
 * layer (§3.3, off by default) is a second table beside the first rather
 * than a second string at every place the markup names something. And the
 * tree accounts for every Han character it carries, file by file
 * (`scripts/cjk_ceilings.py`), so the words a reader sees are held where
 * that accounting can see all of them at once.
 *
 * **What is not here.** The reused panels keep their own English strings
 * until the order of work reaches them (ui-spec §11, step 8); they are not
 * translated piecemeal, because a half-translated screen reads worse than
 * either language whole. Fixed strings that come from the service —
 * identifiers, hashes, version ids, route names — are shown as they are and
 * are not translated anywhere.
 */

import type { WorkbenchPhase } from '../views/stageFeedback'

/**
 * The six phases' names, in the order a round runs.
 *
 * The rail shows the code's own six, because those are the six whose state
 * can be read from the service today; the plan's two other vocabularies for
 * "the six phases" disagree with them and with each other (ui-spec §7.2).
 */
export const PHASE_NAMES: Readonly<Record<WorkbenchPhase, string>> = {
  import: '导入',
  locate: '定位',
  suggest: '生成',
  review: '审阅',
  apply: '应用',
  deliver: '交付',
}

/**
 * How a phase stands, in the words a reader acts on.
 *
 * `unknown` is not the service's word: it is what the rail says when the
 * service has answered with no plan at all, so that no phase is claimed
 * where none was named.
 */
export const PHASE_STATES = {
  pending: '等待',
  active: '进行中',
  completed: '已完成',
  unknown: '未认定',
} as const

/** The words the frame and the four screens draw. */
export const TEXT = {
  frame: {
    serviceUnanswered: '本地服务未应答：',
    serviceRefused: '服务拒绝了这次操作：',
    renderReport: '渲染报告',
    renderingReport: '正在渲染…',
    sessionToken:
      '会话令牌只保存在本页内存中，并作为请求头发送。它不在 URL 里，不在 DOM 里，也不在任何日志里。',
    sessionTokenPath: (path: string): string => `服务把它写到了 ${path}。`,
    localOnly: '本页面只与本地服务通信，不加载远程字体、远程脚本或统计分析。',
    readAgain:
      '事件面板读取服务的事件流，并说明连接状态；本页其余内容显示服务所答的任务现状，并在发生变化时重新读取。',
  },
  topBar: {
    switcher: '切换文稿',
    allManuscripts: '查看全部文稿',
    record: '记录',
    settings: '设置',
  },
  rail: {
    label: '任务进度',
    current: (name: string, state: string): string => `当前阶段：${name}（${state}）`,
    none: '尚未认定任何阶段——服务还没有返回计划。',
  },
  sheet: {
    title: '记录',
    close: '关闭',
    tabsLabel: '记录的四个部分',
    tabs: {
      events: '事件',
      plan: '计划',
      artefacts: '产物',
      approvals: '审批',
    },
  },
  settings: {
    title: '设置',
    close: '关闭',
    // Said under a setting whose choice this browser would not remember.
    notRemembered: '此浏览器拒绝记住该选择；关闭页面后失效。',
    theme: {
      label: '主题',
      system: '跟随系统',
      light: '浅色',
      dark: '深色',
    },
    motion: {
      label: '动态效果',
      system: '跟随系统',
      reduced: '降低',
      // Which path decided is named, as the control's own sentence names it.
      on: '动态效果已开启：系统没有要求减少，本页跟随系统。',
      reducedByChoice: '动态效果已降低：你已要求本页收起过渡效果。',
      reducedBySystem: '动态效果已降低：系统要求减少，本页跟随系统。',
    },
    english: {
      label: '英文对照',
      off: '关',
      on: '开',
      note: '英文对照暂未生效：启用后只覆盖新界面，不含记录里的面板。',
    },
    source: {
      label: '建议来源',
      placeholder: '本机占位',
      external: '外部模型',
      note: '外部模型：逐条批准后，把每条可定位意见的脱敏片段发给已授权的模型；本机占位：不调用模型、不外发，只在原文后追加意见。',
      unavailable: '此工作区没有授权外部模型。',
    },
    glossary: '词汇表',
  },
  import: {
    title: '导入文稿',
    lead: '选择文件后，应用会打开系统文件选择框，把文件拷入工作区的素材目录。同名文件不会被覆盖。',
    types: '可导入的类型：Word、PowerPoint、Excel、Markdown、PDF。',
    choose: '选择文件…',
    choosing: '正在打开文件选择框…',
    stepsLabel: '导入步骤',
    steps: {
      copy: { name: '拷入工作区', does: '把所选文件拷入工作区的素材目录。' },
      parse: { name: '解析批注', does: '本地服务从素材目录读出段落与批注。' },
      locate: { name: '定位意见', does: '本地服务把每条批注定位到它所在的段落。' },
    },
    state: {
      waiting: '等待',
      working: '进行中',
      done: '已完成',
      canceled: '已取消',
      refused: '被拒绝',
      service: '由本地服务完成',
    },
    bridgeAbsent: '这个页面没有连到应用外壳，打不开文件选择框。请在 LabCairn 桌面应用里打开导入。',
    serviceSteps: '解析批注与定位意见由本地服务完成；本页只显示文件是否拷入，不显示这两步的结果。',
    whereNotYet: '文件还没有拷入工作区的素材目录。',
    whereWaiting: '文件拷入工作区的素材目录后开始。',
    whereCopied: '位置：工作区的素材目录。',
    whereToRead: (names: string): string => `读取位置：工作区的素材目录（${names}）。`,
    copied: (count: number): string => `已拷入 ${count} 个文件。`,
    copiedSome: (copied: number, refused: number): string =>
      `已拷入 ${copied} 个文件，另有 ${refused} 个没有拷入。`,
    copiedNone: '所选文件都没有拷入工作区的素材目录。',
    canceled: '没有选择文件，工作区的素材目录没有变化。',
    bridgeRefused: '应用拒绝了这次拷入：',
    renamed: (name: string, target: string): string =>
      `素材目录里已有 ${name}，没有覆盖，另存为 ${target}。`,
    fileReasons: {
      'unsupported-extension':
        '不支持的文件类型：只接受 Word、PowerPoint、Excel、Markdown 和 PDF。',
      'source-missing': '找不到这个文件，它可能已被移动或删除。',
      'not-a-file': '这不是一个文件。',
      'too-large': '文件超过大小上限：本地服务读不了更大的文件。',
      'outside-source-root': '目标位置不在素材目录之内，应用没有写入。',
      'name-exhausted': '素材目录里已有同名文件，应用找不到可用的新名字，没有覆盖已有文件。',
      'copy-failed': '拷贝失败，文件没有拷入。',
      unknown: '应用没有说明原因。',
    },
    bridgeRefusals: {
      arguments: '页面传了参数；这个调用不接受任何参数。',
      origin: '这次调用不是来自应用自己的页面。',
      'workspace-unavailable': '找不到工作区，无法拷入文件。',
      'workspace-config-unreadable': '读不了工作区的配置，无法确定素材目录。',
      'source-root-missing': '工作区里没有素材目录，无法拷入文件。',
      'source-root-outside-workspace': '工作区配置的素材目录不在工作区之内。',
      'dialog-failed': '文件选择框没有打开。',
      'invalid-response': '应用返回了无法识别的结果。',
      'ipc-failed': '应用没有应答这次拷入。',
    },
    unrecognised: (code: string): string => `应用没有说明原因（${code}）。`,
  },
  manuscripts: {
    title: '你的文稿',
    remaining: (count: number): string => `还剩 ${count} 条`,
    allHandled: '已全部处理',
    pending: (count: number): string => `${count} 条意见待处理`,
    failed: (count: number): string => `${count} 个任务出错`,
    opinions: (count: number): string => `${count} 条意见`,
    lastChanged: (date: string): string => `最近改动 ${date}`,
    nextComment: '导师意见',
    continue: '继续处理意见',
    applyAndExport: '应用并导出',
    allDecided: (total: number): string => `${total} 条意见已全部处理。`,
    noOpinions: '本轮还没有意见。',
    failedImport: '导入失败',
    failedSuggest: '建议生成失败',
    failedOther: '任务出错',
    seeReason: '查看原因',
    others: '其他文稿',
    noneOthers: '工作区里没有其他文稿。',
    open: '打开',
    /**
     * Said before the counts when this page is not drawing the service's
     * opinions.
     *
     * The reason is what the page knows about why, and no more: a read
     * that failed is not a service that was silent, and a list that came
     * back empty is not one that did not answer.
     */
    sampleNote: {
      reading: '正在读取本地服务；读到之前，',
      roundNamed: '本地服务给出了轮次，但这一轮的意见没有读到；',
      noRound: '本地服务应答了，但没有返回轮次；',
      roundUnread: '没有读到本地服务的轮次；',
      sentence: (reason: string): string =>
        `样例数据：${reason}本页的意见数字与引用的导师意见来自样例轮次。`,
    },
  },
  review: {
    label: '审阅台',
    opinions: '意见',
    count: (total: number): string => `${total} 条`,
    filter: '意见筛选',
    all: '全部',
    open: '待处理',
    openCount: (count: number): string => `待处理 ${count}`,
    noneOpen: '没有待处理的意见',
    noneOpenWhy: (total: number): string => `${total} 条意见都已处理。`,
    applyAndExport: '应用并导出',
    showAll: '查看全部意见',
    noOpinions: '本轮没有意见',
    manuscript: '文稿',
    readOnly: '只读',
    decision: '处理',
    opinionAt: (ordinal: number, total: number): string => `意见 ${ordinal} / ${total}`,
    paragraph: (index: number): string => `第 ${index} 段`,
    unplaced: '未定位',
    comment: '导师意见',
    rewrite: '建议改文',
    grounds: '依据',
    legendRemoved: '删除的内容',
    legendAdded: '新增的内容',
    sourceExternal: '外部模型',
    sourcePlaceholder: '本机占位',
    rewriteUnplaced: '未定位的意见不生成改文。',
    rewriteNone: '本轮还没有为这条意见生成改文。',
    cites: (count: number): string => `这条建议引用了 ${count} 份材料：`,
    citesNone: '这条建议没有引用任何材料。',
    citesPlaceholder: '本机占位不引用材料。',
    anchorLocated: (index: number): string => `已定位到第 ${index} 段。`,
    anchorUncertain: '定位不确定：服务找到的位置可能有偏差。',
    anchorUnplaced: '未定位：在文稿中找不到对应的文字范围。',
    allDecided: (total: number): string => `${total} 条意见已全部处理。`,
    // The four verdicts, in the words a reader acts on.
    accept: '接受',
    reject: '拒绝',
    partly: '部分接受',
    needsEvidence: '标记为待补证据',
    chips: {
      open: '待处理',
      accepted: '已接受',
      partly_accepted: '部分接受',
      rejected: '已拒绝',
      needs_evidence: '待补证据',
    },
    // What each choice means, said under the buttons.
    meanOpen: '选择一种处理方式；决定后可以撤销。',
    meanAccepted: '已接受：应用时会把这处改写写入文稿。',
    meanPartly: '部分接受：应用时会写入这处改写，并保留一条意见回复。',
    meanRejected: '已拒绝：应用时不会改动这里。',
    meanNeedsEvidence: '待补证据：暂不决定，等依据补齐后再处理。',
    meanNoSuggestion: '这条意见没有建议改文，暂时不能接受。',
    heldHere: '已记录在本页，尚未提交到服务。',
    refused: '服务拒绝了这次裁决：',
    undo: '撤销',
    undoStrip: (chip: string, ordinal: number): string => `${chip}意见 ${ordinal}`,
    // The suggestion loop.
    loop: '生成建议改文',
    loopNote:
      '为本轮待处理的意见生成改写建议。本机占位在本机作答，不外发任何内容；外部模型会收到每条意见的脱敏片段，需要工作区的授权记录。',
    loopNoProvider:
      '外部模型暂不可用：工作区的授权记录（外部模型会使用的提供方与模型）没有交给本页。没有提供方的批准申请，问的是一件不存在的事。',
    loopModePlaceholder: '本机占位（不调用模型，不外发）',
    loopModeExternal: '外部模型（经过授权，逐条批准）',
    loopRun: '生成建议',
    loopRunning: '正在生成…',
    loopRecord: '建议生成记录',
    loopMode: '模式',
    loopModel: '模型',
    loopRequests: '请求数',
    loopTokens: '预估令牌',
    loopRecorded: '已记录建议',
    loopSkipped: '跳过的意见',
    loopStoppedBy: '停止原因',
    loopStoppedNone: '无——每条待处理的意见都走完了',
    loopStopRequestBudget: '达到请求数上限',
    loopStopTokenBudget: '达到令牌数上限',
    loopStopFailures: '一条意见连续失败次数过多',
    loopFailed: '建议生成失败',
    loopRefused: '服务拒绝了外部模型生成',
    loopRetry: '重新生成',
    loopUsePlaceholder: '改用本机占位',
  },
  apply: {
    label: '应用并导出',
    measuring: '正在测量这一轮将写入的修改…',
    willWrite: (changes: number, paragraphs: number): string =>
      `将写入 ${changes} 处修改，涉及 ${paragraphs} 个段落。`,
    left: (pending: number, rejected: number): string =>
      pending > 0 && rejected > 0
        ? `另有 ${pending} 条意见未处理、${rejected} 条被拒绝。`
        : pending > 0
          ? `另有 ${pending} 条意见未处理。`
          : rejected > 0
            ? `另有 ${rejected} 条意见被拒绝。`
            : '',
    apply: '应用修改并生成交付物',
    applying: '正在写入…',
    cancel: '取消',
    applied: '已应用',
    cancelled:
      '本轮已取消：在发布检查点停止，未再发布任何内容。尚未使用的批准仍然有效，可以从头重新应用。',
    cancelAccepted: (accepted: boolean): string =>
      `已接受取消——将在本轮的下一个检查点生效${accepted ? '' : '（未被接受）'}。`,
    refused: '服务拒绝了这次应用：',
    previewRefused: '服务拒绝测量这一轮：',
    preview: '将写入',
    written: '已写入',
    showChanges: '查看修改',
    hideChanges: '收起修改',
    noChanges: '这一轮没有可写入的修改。',
    paragraph: (index: number): string => `第 ${index} 段`,
    whole: '整条接受',
    part: '部分接受',
    backToReview: '回到审阅台处理其余意见',
    deliverables: '交付物',
    willProduce: '应用后将生成四份交付物：',
    kinds: {
      marked: { name: '带批注稿', use: '保留每处修改的痕迹，供逐条核对。' },
      clean: { name: '清洁稿', use: '已应用全部修改的成稿。' },
      response_table: { name: '意见回复表', use: '逐条意见的回复。' },
      quality_report: { name: '质量报告', use: '这一轮的质量核对结果。' },
    },
    toExport: '待导出',
    exported: '已导出',
    export: '导出',
    exportAgain: '再次导出',
    missing: (name: string): string => `服务没有返回${name}。`,
    bytes: (size: number): string => `${size} 字节`,
    quality: '质量核对',
    qualityPending: '正在运行六项核对…',
    qualityFailed: '服务未应答质量核对：',
    qualityNote: '对本轮清单运行的六项核对；未通过的一项会列出使它未通过的事实。',
    checkPassed: '通过',
    checkFailed: '未通过',
    opinion: (id: string): string => `意见 ${id}`,
    expected: (value: string): string => `应为 ${value}`,
    actual: (value: string): string => `实际为 ${value}`,
  },
} as const

/**
 * The interface's vocabulary: each word the reader meets, and what the
 * record's English panels call it.
 *
 * **Why the glossary is here and always in English.** The panels reused
 * behind 记录 keep their own English until the order of work reaches them
 * (ui-spec §11, step 8), so a reader who opens the record sheet meets words
 * this interface does not use. The glossary is the bridge: the Chinese word
 * on the left, the English one the panels use on the right. It is the
 * design's own list, verbatim (`docs/design/ui-spec-2026-12-05.md` §8).
 */
export const GLOSSARY: readonly (readonly [zh: string, en: string])[] = [
  ['文稿', 'Manuscript'],
  ['任务', 'Task'],
  ['轮次', 'Round'],
  ['意见', 'Opinion'],
  ['定位', 'Locate'],
  ['未定位', 'Unplaced'],
  ['建议改文', 'Suggested rewrite'],
  ['依据', 'Evidence'],
  ['处理', 'Verdict'],
  ['接受', 'Accepted'],
  ['部分接受', 'Partly accepted'],
  ['拒绝', 'Rejected'],
  ['待补证据', 'Needs evidence'],
  ['应用', 'Apply'],
  ['预览', 'Preview'],
  ['交付物', 'Deliverable'],
  ['阶段', 'Phase'],
  ['本机占位', 'Local placeholder'],
  ['外部模型', 'External model'],
  ['批准', 'Approval'],
  ['工作区', 'Workspace'],
]

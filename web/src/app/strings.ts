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
  },
  settings: {
    title: '设置',
    close: '关闭',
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
} as const

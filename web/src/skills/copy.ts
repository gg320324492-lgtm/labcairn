/**
 * The Skills surfaces' own words, in Chinese.
 *
 * **Why a table of their own.** The Skills library is drawn in the design
 * system's language but it is not one of the workbench's four screens, so
 * its copy lives beside its components rather than in `app/strings.ts`.
 * One table, so a reader checking a label against the design opens a single
 * file.
 *
 * **What is translated and what is not.** The design draws a Skill by a
 * role pseudonym it is given and by counts over closed vocabularies. The
 * vocabularies are the service's English words; the bar labels are the one
 * place the interface translates them, because a reader checking a count
 * against a manuscript reads a label. **The prompt lines are not here**:
 * they are what the model receives, so they are drawn verbatim in the
 * service's own English.
 */

/** The six counts the detail sheet draws, in the order the design lists them. */
export const SKILL_STAT_LABELS = {
  papers: '来源论文',
  versions: '版本',
  comments: '批注',
  changes: '修订',
  decisions: '决定',
  edits: '应用编辑',
} as const

/** One of the three count families' headings, and the note under a family. */
export const SKILL_FAMILY_TITLES = {
  editKinds: '编辑种类',
  phrasingMoves: '措辞动作',
  decisionPatterns: '决定模式',
} as const

/**
 * The service's closed vocabularies, in the interface's words.
 *
 * A label the map does not hold is drawn as the service sent it, never
 * hidden: a vocabulary the interface grew but did not translate is a word a
 * reader can still check.
 */
export const SKILL_EDIT_KIND_LABELS: Readonly<Record<string, string>> = {
  insert: '插入',
  delete: '删除',
  move: '移动',
}

export const SKILL_PHRASING_MOVE_LABELS: Readonly<Record<string, string>> = {
  add: '增加',
  cut: '删减',
  compress: '压缩',
  expand: '扩写',
  reword: '改写',
  reorder: '重排',
}

export const SKILL_DECISION_PATTERN_LABELS: Readonly<Record<string, string>> = {
  verdict_accepted: '审阅接受',
  verdict_partly_accepted: '审阅部分接受',
  verdict_rejected: '审阅拒绝',
  verdict_pending: '审阅待定',
  response_addressed: '已回应',
  response_partially_addressed: '部分回应',
  response_not_addressed: '未回应',
  response_pending: '待回应',
  undecided: '未决定',
}

export const SKILL_SOURCE_KIND_LABELS: Readonly<Record<string, string>> = {
  feedback_event: '批注',
  revision_event: '修订',
  decision: '决定',
  edit_action: '编辑',
}

/** The table a label is looked up in, or the label itself when it is unknown. */
export function skillLabel(table: Readonly<Record<string, string>>, label: string): string {
  return table[label] ?? label
}

/** The interface's sentences. A function is a sentence with placeholders. */
export const SKILL_TEXT = {
  sidebar: {
    title: '风格',
    add: '提炼一个风格',
    empty: '还没有风格。',
    emptyHint: '从导师标注过的论文中提炼一个风格，之后每一轮都可以选用。',
    signedOut: '登录后可以使用风格库。',
    loading: '正在读取风格…',
    loadFailed: (message: string): string => `风格库未能读取：${message}`,
    /** The row's trailing fact: papers distilled from, and changes counted. */
    count: (papers: number, changes: number): string => `${papers} 篇论文 · ${changes} 处改动`,
    archived: '已归档',
  },
  detail: {
    close: '关闭',
    loading: '正在读取风格…',
    notFound: '找不到这个风格，或它属于另一个组织。',
    rounds: (count: number): string => `${count} 轮选用`,
    active: '启用',
    archived: '已归档',
    phrasingHint: '一次措辞动作是标记者改动过的段落。',
    provenanceLabel: '来源',
    provenanceNote: '每一个计数都追溯到链条中的一行；这里显示的是合计。',
    promptTitle: '代理读取的提示',
    guard:
      '风格是从导师标注过的论文中提炼出的修订风格；代号是角色，不是人名。' +
      '风格只保留计数和来源 id，不保留任何文稿文字，也不保留人名。',
    archive: '归档',
    archiveNote: '归档会把风格移出选用，但保留它的全部记录。',
    use: '用于本轮',
    archivedNote: '已归档的风格只可查看，不能再被选用。',
  },
} as const

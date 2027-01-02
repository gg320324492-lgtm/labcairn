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
 * **The reused panels' words are here too, in two tables.** Step 8 of the
 * order of work (ui-spec §11) reached them: `PANELS` is their Chinese, and
 * `PANELS_EN` is the English second layer beside it (§3.3, off by default).
 * Both are typed against one shape, `PanelWords`, so a key one table carries
 * and the other lacks is a compile error rather than a sentence a reader
 * never sees.
 *
 * **What is not translated anywhere.** Fixed strings that come from the
 * service — identifiers, hashes, version ids, route names, the status and
 * severity vocabularies a route answers with — are shown as they are. So is
 * a refusal in the service's own words: the reason and the message a route
 * answered with are quoted, and a quotation is not the layer's to rewrite.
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
    // The frame says what state the service is in, and nothing about where
    // the service runs or where a session token is kept: the interface
    // describes what the reader can do, not what stays on the machine
    // (`docs/acceptance/interface-locality-copy-2026-12-10.md`).
    serviceUnanswered: '服务未应答：',
    serviceRefused: '服务拒绝了这次操作：',
    refusalInEvidence: '原因见证据面板。',
    serviceFailed: (status: number): string => `服务内部出错（HTTP ${status}），没有给出原因。`,
    renderReport: '渲染报告',
    renderingReport: '正在渲染…',
    readAgain:
      '事件面板读取服务的事件流，并说明连接状态；本页其余内容显示服务所答的任务现状，并在发生变化时重新读取。',
    renderErrorTitle: '页面渲染出错',
    renderErrorBody: '这一屏没有画出来。可以重试，或回到首页。',
    renderErrorRetry: '重试',
    renderErrorHome: '回到首页',
    loadingWorkbench: '正在载入工作台…',
  },
  topBar: {
    home: '返回首页',
    switcher: '切换文稿',
    allManuscripts: '查看全部文稿',
    record: '记录',
    settings: '设置',
    current: '当前文稿',
    loading: '正在读取…',
    searchPlaceholder: '搜索文稿',
    noMatches: '没有匹配的文稿。',
    noOther: '没有其他文稿。',
  },
  workbenchRail: {
    navLabel: '主导航',
    sectionWorkspace: '工作区',
    sectionSystem: '系统',
    brandSub: '审阅工作台',
    workspaceSub: '当前工作区',
    defaultWorkspace: '默认工作区',
    workspaceLink: (name: string): string => `返回工作区：${name}`,
    projects: '项目',
    import: '导入',
    review: '审阅台',
    apply: '交付',
    settings: '设置',
    record: '记录',
    openSettings: '打开设置面板',
    openRecord: '打开记录面板',
    contextTitle: '导入策略',
    contextPolicy: '同名文件不覆盖',
    contextSub: '素材写入工作区，同名不覆盖。',
    status: '审阅工作台',
    crumbsLabel: '当前位置',
    workspaceCrumb: '工作区',
    screens: {
      manuscripts: '项目',
      import: '导入',
      review: '审阅台',
      apply: '交付',
    },
  },
  rail: {
    label: '任务进度',
    current: (name: string, state: string): string => `当前阶段：${name}（${state}）`,
    none: '尚未认定任何阶段——服务还没有返回计划。',
    waiting: '尚无已开始的阶段。',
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
      note: '开启后，记录里的面板显示英文；主界面始终是中文，服务原话照录。',
    },
    source: {
      label: '建议来源',
      placeholder: '本机占位',
      external: '外部模型',
      // Said under the row when the choice cannot be made here. It names
      // the state and not the reason: the reason is the service's to give,
      // and a sentence about what a workspace authorises is a sentence the
      // interface has to take back when the model is reached another way.
      unavailable: '外部模型暂不可用。',
    },
  },
  models: {
    // The model registry's pickers. A model is named by the display name the
    // registry gave it and by nothing else: no field here takes an address
    // or a key, because the registry holds both and the reader picks neither.
    label: '模型',
    title: '选择模型',
    chipLabel: '选择模型，打开列表',
    loading: '正在读取模型…',
    failed: '模型列表暂不可用。',
    none: '暂无可用模型。',
    unavailable: '暂不可用',
  },
  import: {
    eyebrow: '阶段 1 · 导入',
    title: '导入文稿',
    lead: '选择文件后，页面会把文件交给服务，由服务拷入工作区的素材目录，并建立项目、版本与审阅轮。同名文件不会被覆盖。',
    types: '可导入的类型：Word、PowerPoint、Excel、Markdown、PDF。',
    railLabel: '导入流程与工作区上下文',
    flowLabel: '导入流程',
    contextTitle: '工作区上下文',
    contextWorkspaceSub: '当前工作区',
    contextMaterials: '素材目录',
    contextPolicy: '同名策略',
    contextPolicyValue: '不覆盖',
    contextTypes: '允许类型',
    contextTypesValue: (count: number): string => `${count} 种`,
    contextFile: '当前文件',
    contextProject: '项目名称',
    contextNoFile: '尚未选择文件',
    contextNoProject: '尚未确定',
    stageLabels: {
      choose: '选择文件',
      confirm: '确认信息',
      process: '导入处理',
      done: '导入完成',
    },
    flow: {
      choose: '选择文件',
      confirm: '确认信息',
      process: '导入处理',
      done: '完成',
    },
    flowStates: {
      waiting: '等待',
      current: '当前步骤',
      done: '已完成',
      invalid: '校验未通过',
      failed: '处理失败',
      failedAt: (step: string): string => `失败于${step}`,
    },
    meter: {
      idle: '等待选择',
      preview: '当前步骤',
      invalid: '校验未通过',
      uploading: '正在处理',
      failed: '处理失败',
      failedAt: (step: string): string => `失败于${step}`,
      done: '已完成',
    },
    stage: {
      previewTitle: '准备导入',
      uploadingTitle: '正在导入',
      failedTitle: '导入失败',
      doneTitle: '导入完成',
      previewLede: '文件已就绪；确认项目名称与保存位置后开始导入。',
      uploadingLede: '文件已交给服务，正在拷入工作区并建立项目与审阅轮。',
      failedLede: '导入没有完成；查看证据与诊断后重试或重新选择文件。',
      doneLede: '项目与审阅轮已经建立，可以打开审阅台继续处理。',
      unsupportedLede: (name: string): string => `${name} 不是可导入的文稿类型。`,
      invalidLede: '文件未通过导入前校验，请重新选择。',
    },
    chip: {
      idle: '等待选择',
      preview: '待确认',
      uploading: '进行中',
      failed: '失败',
      invalid: '无法导入',
      done: '已完成',
    },
    next: {
      label: '下一步',
      idle: '选择一份文稿，确认项目名称与保存位置。',
      preview: '检查项目名称与保存位置，然后开始导入。',
      uploading: '请保持页面打开，完成后会显示审阅轮与下一步。',
      failed: '重新选择一份完整的文稿，或确认文件已修复后直接重试导入。',
      invalid: '请重新选择一份受支持的文稿。',
      done: '打开审阅台查看正文与意见，或再导入一份文稿。',
    },
    problemTitles: {
      import_unsupported_file: '文件类型不支持',
      import_empty: '文件内容为空',
      import_too_large: '文件超过大小上限',
      other: '文件无法导入',
    },
    problemChips: {
      import_unsupported_file: '类型不支持',
      import_empty: '内容为空',
      import_too_large: '文件过大',
      other: '无法导入',
    },
    fileTypes: {
      docx: 'Word 文稿',
      pptx: 'PowerPoint 演示文稿',
      xlsx: 'Excel 表格',
      md: 'Markdown 文稿',
      pdf: 'PDF 文稿',
      generic: '未知类型',
    },
    fileTags: {
      readable: '可解析',
      broken: '结构损坏',
      failed: '未能入库',
      notWritten: '未写入工作区',
      uploading: '正在导入',
      written: '已写入工作区',
      duplicate: '重复内容',
      renamed: '已另存',
    },
    fileCardTitle: '本次文件',
    previewOverlay: {
      brokenTitle: '无法解析',
      brokenBody: '文件结构损坏',
      writtenTitle: '已写入工作区',
      writtenBody: '等待打开审阅台',
    },
    chooseTitle: '选择文稿',
    chooseHint: '把文稿交给服务，由服务拷入工作区素材目录。',
    settingsTitle: '导入设置',
    settingsMeta: '项目名称与重复策略',
    projectHint: '项目名称用于审阅台与版本归档；已有同名项目时不会新建项目。',
    editable: '可编辑',
    duplicateTitle: '相同内容已经导入过',
    duplicateTags: {
      project: '沿用已有项目',
      version: '沿用已有版本',
      noNew: '不会新建项目',
    },
    fileReady: '文件已就绪，等待确认。',
    locationTitle: '文件路径',
    locationMeta: '同名不覆盖',
    saveLocation: '保存位置',
    saveLocationMeta: '工作区素材目录 · 同名不覆盖',
    copyPath: '复制路径',
    copiedPath: '已复制路径',
    copyPathFailed: '复制失败，请手动选择路径。',
    copyTargetPath: '复制目标路径',
    copyWorkspacePath: '复制工作区路径',
    copySavePath: '复制保存位置',
    copyProjectId: '复制项目编号',
    copyVersionId: '复制版本编号',
    copyId: '复制',
    copiedId: '已复制',
    copyIdFailed: '复制失败，请手动选择编号。',
    allowedTypesTitle: '允许导入的类型',
    allowedTypesMeta: (count: number): string => `${count} 种文稿格式`,
    typeTiles: [
      { name: 'Word 文稿', hint: '文字文稿' },
      { name: 'PowerPoint 文稿', hint: '演示文稿' },
      { name: 'Excel 表格', hint: '表格文件' },
      { name: 'Markdown 文稿', hint: '纯文本文稿' },
      { name: 'PDF 文稿', hint: '便携文稿' },
    ],
    inspectorLabel: '操作与摘要',
    actionsTitle: '操作',
    summaryTitle: '摘要',
    nextTitle: '下一步',
    inspectorHints: {
      idle: '选择一份文稿后，确认项目名称与保存位置。',
      preview: '确认项目名称与保存位置后，开始导入。',
      previewDuplicate: '开始导入会沿用已有项目与版本，不会新建项目。',
      uploading: '文件正在处理，请保持页面打开。',
      failed: '技术详情中的原始错误，可直接复制给开发或排障同事。',
      invalid: '当前文件不在允许的类型中，开始导入已禁用；请重新选择文件。',
      done: '打开审阅台查看正文与意见；也可以再导入一份文稿。',
    },
    tips: {
      idle: ['选择一份文稿', '确认项目名称与保存位置', '开始导入'],
      preview: ['确认项目名称', '检查目标路径', '开始导入并进入审阅台'],
      uploading: ['等待服务完成处理', '查看步骤记录', '完成后打开审阅台'],
      failed: ['确认文件能正常打开', '重新选择完整文稿', '仍失败时复制诊断编号'],
      invalid: ['改为支持的文稿类型', '重新选择文件', '当前文件不会写入工作区'],
      done: ['打开审阅台查看正文', '需要时再导入一份', '查看版本记录'],
    },
    summary: {
      workspace: '工作区',
      project: '项目名称',
      duplicate: '同名项目',
      duplicateExisting: '已存在 · 沿用',
      duplicateNew: '将新建项目',
      savePolicy: '保存策略',
      savePolicyValue: '不覆盖',
      file: '文件',
      size: '大小',
      type: '类型',
      failedStep: '失败步骤',
      importSteps: '导入步骤',
      stepsDone: (done: number, total: number): string => `${done} / ${total} 已完成`,
      counts: '批注 / 意见',
      countsValue: (comments: number, opinions: number): string =>
        `${comments} 条 / ${opinions} 条`,
      status: '状态',
      support: '支持状态',
      supportUnsupported: '不支持',
      writeState: '写入状态',
      notWritten: '未写入工作区',
      allowedTypes: '允许类型',
      allowedTypesValue: (count: number): string => `${count} 种`,
      fileType: '文件类型',
      projectId: '项目编号',
      versionId: '版本编号',
      comments: '批注',
      opinions: '意见',
      commentsUnit: '条批注',
      opinionsUnit: '条意见',
      readyForReview: '审阅轮已就绪',
      uploadingValue: '正在导入',
      failedValue: '导入失败',
    },
    stepsRecord: '步骤记录',
    stepsAllDone: (count: number): string => `${count} 个步骤已完成`,
    stepsCounts: (succeeded: number, failed: number, pending: number): string =>
      `${succeeded} 个已完成 · ${failed} 个失败 · ${pending} 个等待`,
    technicalMeta: '原始错误 · 排障用',
    copyRawError: '复制原始错误',
    copiedRawError: '已复制原始错误',
    copyRawErrorFailed: '复制失败，请手动选择原始错误。',
    evidenceTitle: '证据与诊断',
    evidenceMetaOpen: '技术详情已展开',
    evidenceMetaClosed: '原始错误仅排障时展开',
    jobFailedUnknown: '导入失败：服务没有给出可读的原因。',
    importAnother: '再导入一份',
    reselectFile: '重新选择文件',
    overviewTitle: '服务步骤',
    sizeBytes: (size: number): string => `${size} 字节`,
    choose: '选择文件…',
    choosing: '正在读取文件…',
    chooseAgain: '重新选择',
    start: '开始导入',
    starting: '正在导入…',
    previewLabel: '导入预览',
    projectNameLabel: '项目名称',
    workspaceLabel: '工作区',
    targetLabel: '目标路径',
    filesLabel: '待导入文件',
    selectedFile: (name: string, size: number): string => `${name}（${size} 字节）`,
    unknownPath: '尚未确定',
    notReady: '工作区尚未就绪，导入会被拒绝。',
    remedies: {
      workspace_missing: '工作区目录不存在，请先运行 labcairn init 初始化。',
      workspace_not_initialised: '工作区还没有初始化，请先运行 labcairn init。',
    },
    /** Why a chosen file cannot be imported, keyed by the service's refusal code. */
    problems: {
      import_unsupported_file:
        '不支持的文件类型：只接受 Word、PowerPoint、Excel、Markdown 和 PDF。',
      import_empty: '文件是空的，没有可导入的内容。请选择非空文件。',
      import_too_large: '文件超过大小上限，无法导入。',
      import_content_invalid: '上传的文件内容无法读取，请重新选择文件。',
      import_workspace_missing: '工作区不存在，无法导入。',
      import_file_missing: '找不到要导入的文件。',
      import_ingest_failed: '文件无法解析，可能已损坏或不是受支持的文稿。请确认文件完整后重试。',
      import_round_missing: '导入已写入版本，但没有建立审阅轮。请重试导入。',
    },
    diagnosticLabel: '诊断编号：',
    technicalDetails: '技术详情',
    technicalErrorLabel: '原始错误：',
    copyDiagnostic: '复制诊断编号',
    copiedDiagnostic: '已复制诊断编号',
    copyDiagnosticFailed: '复制失败，请手动选择诊断编号。',
    duplicatePreview: (project: string): string =>
      `相同内容已经导入过：项目「${project}」。再次导入会沿用已有项目与版本，不会新建。`,
    duplicateJob: (project: string): string =>
      `相同内容已经导入过：项目「${project}」。本次没有新建项目或版本，将沿用已有项目。`,
    contextFailed: '读取导入位置失败：',
    uploadFailed: '导入请求失败：',
    remedyUnknown: '请检查工作区配置。',
    jobTitle: '导入任务',
    jobState: {
      queued: '排队中',
      running: '进行中',
      succeeded: '已完成',
      failed: '失败',
    },
    stepState: {
      pending: '等待',
      running: '进行中',
      succeeded: '已完成',
      failed: '失败',
    },
    jobStepsLabel: '导入任务步骤',
    jobSteps: {
      copy: '拷入工作区',
      task: '建立任务',
      project: '建立项目',
      ingest: '入库',
      version: '建立版本',
      extract: '解析批注',
      locate: '定位意见',
      round: '审阅轮',
    },
    jobSucceeded: (project: string): string => `导入完成：${project}。`,
    jobFailed: '导入失败：',
    jobRunning: '导入正在进行。',
    jobProject: (project: string, version: string): string => `项目 ${project} · 版本 ${version}`,
    jobCounts: (comments: number, opinions: number): string =>
      `批注 ${comments} 条 · 意见 ${opinions} 条`,
    jobSaved: (path: string): string => `保存位置：${path}`,
    notices: {
      non_docx_no_comments: '这种格式没有 Word 批注，审阅台会显示正文并说明缺口。',
      source_unreadable: '文件无法读取，审阅台不会显示正文。',
      no_comments: '文稿里没有批注。',
      empty_source: '文件里没有可显示的正文。',
      unsupported_source: '这种格式暂不支持在审阅台显示。',
    },
    openReview: '打开审阅台',
    retry: '重试导入',
    inputMethods: '输入方式：浏览器文件选择、桌面外壳、命令行。',
    continueTitle: '没有桌面外壳时',
    continueText: '可以在浏览器里直接选择文件导入，也可以在终端运行下面的命令继续：',
    stepsLabel: '导入步骤',
    steps: {
      copy: { name: '拷入工作区', does: '把所选文件拷入工作区的素材目录。' },
      parse: { name: '解析批注', does: '服务从素材目录读出段落与批注。' },
      locate: { name: '定位意见', does: '服务把每条批注定位到它所在的段落。' },
    },
    state: {
      waiting: '等待',
      working: '进行中',
      done: '已完成',
      canceled: '已取消',
      refused: '被拒绝',
      service: '由服务完成',
    },
    bridgeAbsent: '这个页面没有连到应用外壳，打不开文件选择框。请在 LabCairn 桌面应用里打开导入。',
    serviceSteps: '导入任务由服务完成；页面显示每一步的状态、错误码与诊断编号。',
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
      'too-large': '文件超过大小上限：服务读不了更大的文件。',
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
      reading: '正在读取服务；读到之前，',
      roundNamed: '服务给出了轮次，但这一轮的意见没有读到；',
      noRound: '服务应答了，但没有返回轮次；',
      roundUnread: '没有读到服务的轮次；',
      sentence: (reason: string): string =>
        `样例数据：${reason}本页的意见数字与引用的导师意见来自样例轮次。`,
    },
  },
  review: {
    label: '审阅台',
    opinions: '意见',
    opinionList: '意见列表',
    opinionDetailEmpty: '选择一条意见',
    outline: '大纲',
    // **Where the screen's data came from.** The note is a sentence a reader
    // acts on — it says whether the numbers and the quoted remarks are the
    // workspace's or a sample's — so it is in the interface's language, in
    // the table rather than in the two screens' JSX. It used to be an English
    // sentence written at each screen, which `strings.test.ts` could not see;
    // the packaged build drew it in English on `#/apply` and `#/review`.
    dataSource: {
      live: (project: string, version: string): string =>
        `实时数据：读自服务的 /review 路由，本轮为 ${project} / ${version}。`,
      namedButSample: (
        project: string,
        version: string,
        sampleProject: string,
        sampleVersion: string,
      ): string =>
        `样例数据：服务给出了轮次 ${project} / ${version}，但它的 /review 路由没有应答，` +
        `本页取自样例轮次 ${sampleProject} / ${sampleVersion}。`,
      sample: (project: string, version: string): string =>
        `样例数据：服务没有返回轮次，本页取自样例轮次 ${project} / ${version}。`,
    },
    // **A failed read is drawn as a failure, not as the sample.** The
    // sentence says what happened and what the reader can do; the sample's
    // banner stays for a workspace that answered with no round at all.
    readFailed: {
      title: '这一轮没有读到',
      body: '服务的 /review 路由这次没有应答，本页没有回退到样例数据。',
      retry: '重试',
    },
    // **Before the answer lands, and when there is no round to draw.** The
    // screen never fills either state with a sample round: a reader's own
    // project is never replaced by the fixture while the service is thinking
    // or when the workspace holds nothing yet.
    readPending: {
      body: '正在读取这一轮的文稿与意见…',
    },
    readEmpty: {
      title: '工作区还没有可审阅的轮次',
      body: '这里只显示你的工作区里的项目版本，不会用样例数据代替。请先在“导入”里建立项目版本，再回到审阅台。',
    },
    count: (total: number): string => `${total} 条`,
    filter: '意见筛选',
    all: '全部',
    open: '待处理',
    openCount: (count: number): string => `待处理 ${count}`,
    noneOpen: '没有待处理的意见',
    noneOpenWhy: (total: number): string => `${total} 条意见都已处理。`,
    applyAndExport: '应用并导出',
    viewApplyResult: '查看应用结果',
    showAll: '查看全部意见',
    noOpinions: '本轮没有意见',
    noOpinionsDetail: {
      title: '本轮没有意见',
      body: '没有可处理的审阅意见，也不会显示无效的裁决按钮。文稿正文与科学断言仍可查看。',
    },
    pickOpinion: {
      title: '没有选中的意见',
      body: '从上方时间线选择一条意见，或把筛选切回“全部”，即可继续处理。',
    },
    topline: {
      summary: (total: number, decided: number, assertions: string): string =>
        `${total} 条意见 · 已处理 ${decided}/${total} · ${assertions}`,
      summaryNoOpinions: (assertions: string): string => `0 条意见 · ${assertions}`,
      pdfEmpty: 'PDF 无批注',
      noOpinions: '本轮没有意见',
      done: '已处理完成',
      inProgress: '处理中',
      mixed: '含待补证据',
      zeroWriteMixed: '零写入混合',
      appliedZero: '未写入修改',
    },
    doneDetail: '可以继续调整单条裁决，或应用并导出。',
    doneDetailMixed: (accepted: number, rejected: number, needsEvidence: number): string =>
      `已接受 ${accepted} · 已拒绝 ${rejected} · 待补证据 ${needsEvidence}；可以继续调整单条裁决，或应用并导出。`,
    pendingNotice: (pending: number, decided: number, total: number): string =>
      `还有 ${pending} 条意见待处理；已处理 ${decided} / ${total}。`,
    appliedZero: {
      title: '本轮应用未写入修改',
      body: (accepted: number, rejected: number, needsEvidence: number): string =>
        `已接受 ${accepted} · 已拒绝 ${rejected} · 待补证据 ${needsEvidence}。本轮应用未写入修改。`,
    },
    decisionTitle: (ordinal: number, total: number): string =>
      `裁决卡 · 意见 ${ordinal} / ${total}`,
    previousOpinion: '上一条意见',
    nextOpinion: '下一条意见',
    focusManuscript: '专注文稿',
    expandDecision: '展开裁决卡',
    collapseDecision: '收起裁决卡',
    closeDrawer: '关闭裁决卡',
    openDecision: '处理意见',
    processOpinion: (ordinal: number, total: number): string => `处理 ${ordinal}/${total}`,
    readingBar: (ordinal: number, summary: string): string => `意见 ${ordinal} · ${summary}`,
    paragraphBadge: (ordinal: number, status: string): string => `意见 ${ordinal} · ${status}`,
    statusMeta: (ordinal: number, place: string): string => `意见 ${ordinal} · ${place}`,
    refusedTitle: '服务拒绝了这次裁决',
    retry: '重试',
    dismiss: '关闭',
    kbd: {
      switchOpinion: '切换意见',
      undo: '撤销',
      closeDrawer: '关闭抽屉',
    },
    manuscript: '文稿',
    projectMeta: (id: string): string => `项目 ${id}`,
    currentOpinion: (ordinal: number, total: number): string => `当前意见 ${ordinal} / ${total}`,
    sourceKind: (kind: string): string => `来源格式：${kind}`,
    sourceKinds: {
      docx: 'Word 文档',
      markdown: 'Markdown 文本',
      text: '纯文本',
      csv: 'CSV 表格',
      pdf: 'PDF 文档',
      pptx: 'PowerPoint 演示',
      xlsx: 'Excel 表格',
      other: '其他格式',
    },
    noticeUnknown: '这个格式有未说明的限制。',
    assertions: {
      title: '科学断言',
      listLabel: '科学断言列表',
      filterLabel: '筛选科学断言',
      summary: (flagged: number, unknown: number, clear: number): string =>
        `待核对 ${flagged} · 证据不足 ${unknown} · 通过 ${clear}`,
      show: '展开科学断言',
      hide: '收起科学断言',
      expandedHint: '按状态分组 · 点击组标题折叠',
      collapsedHint: '默认收起 · 点击展开断言托盘',
      filterAll: (count: number): string => `全部 ${count}`,
      filterNonpass: (count: number): string => `非通过 ${count}`,
      filterFlagged: (count: number): string => `待核对 ${count}`,
      filterUnknown: (count: number): string => `证据不足 ${count}`,
      filterClear: (count: number): string => `通过 ${count}`,
      groupCount: (count: number): string => `${count} 项`,
      emptyFilter: '当前筛选下没有科学断言。',
      unplacedNote: '这条断言未定位到具体段落。',
      locate: (place: string): string => `定位到${place}`,
      unavailable: '科学断言暂不可用。',
      empty: '没有待核对或证据不足的断言。',
      paragraph: (number: number): string => `第 ${number} 段`,
      confidence: (value: number): string => `提取置信度 ${Math.round(value * 100)}%`,
      verdicts: {
        flagged: '待核对',
        unknown: '证据不足',
        clear: '通过',
      },
      rules: {
        statistical_threshold: '统计阈值',
        test_premises: '检验前提',
        sample_size: '样本量',
        randomisation: '随机化',
        blinding: '盲法',
        confounding: '混杂因素',
        effect_size_arithmetic: '效应量算术',
        causal_limit: '因果限度',
        extrapolation_limit: '外推限度',
        confidence_interval: '置信区间',
        uncertainty: '不确定性',
        non_significance_not_no_effect: '不显著不等于无效果',
      },
    },
    hideOpinions: '收起意见栏',
    showOpinions: '展开意见栏',
    hideDecision: '收起处理栏',
    showDecision: '展开处理栏',
    readOnly: '只读',
    decision: '处理',
    opinionAt: (ordinal: number, total: number): string => `意见 ${ordinal} / ${total}`,
    paragraph: (index: number): string => `第 ${index} 段`,
    unplaced: '未定位',
    comment: '导师意见',
    rewrite: '建议改文',
    grounds: '依据',
    // The model's own reason for the rewrite, drawn under the suggestion it
    // belongs to. Absent when the model gave none — no empty claim is drawn.
    suggestionGrounds: '建议理由',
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
    // The quiet inline control on an opinion row: one small trigger per row,
    // and the four verdicts only while that row's menu is open.
    inlineFor: (ordinal: number): string => `处理意见 ${ordinal}`,
    inlineMenu: (ordinal: number): string => `为意见 ${ordinal} 选择处理方式`,
    inlineVerdict: (ordinal: number, label: string): string => `意见 ${ordinal}：${label}`,
    // What each choice means, said under the buttons.
    meanOpen: '选择一种处理方式；决定后可以撤销。',
    meanAccepted: '已接受：应用时会把这处改写写入文稿。',
    meanPartly: '部分接受：应用时会写入这处改写，并保留一条意见回复。',
    meanRejected: '已拒绝：应用时不会改动这里。',
    meanNeedsEvidence: '待补证据：暂不决定，等依据补齐后再处理。',
    meanNoSuggestion: '这条意见没有建议改文，暂时不能接受。',
    meanPickOpinion: '没有选中的意见：从时间线选择一条，或切换到“全部”。',
    heldHere: '已记录在本页，尚未提交到服务。',
    refused: '服务拒绝了这次裁决：',
    undo: '撤销',
    undoStrip: (chip: string, ordinal: number): string => `${chip}意见 ${ordinal}`,
    // The suggestion loop. What the note says is what the control does; what
    // each source sends and where it runs is not the interface's to narrate.
    loop: '生成建议改文',
    loopNote: '为本轮待处理的意见生成改写建议。',
    loopNoProvider: '外部模型暂不可用。',
    loopModePlaceholder: '本机占位',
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
    opinion: (id: string): string => `意见 ${id}`,
    loopStoppedBy: '停止原因',
    loopStoppedNone: '无——每条待处理的意见都走完了',
    loopStoppedNoneWithSkipped: (count: number): string => `无——有 ${count} 条意见未生成建议`,
    loopStopRequestBudget: '达到请求数上限',
    loopStopTokenBudget: '达到令牌数上限',
    loopStopFailures: '一条意见连续失败次数过多',
    loopFailed: '建议生成失败',
    loopRefused: '服务拒绝了外部模型生成',
    loopRetry: '重新生成',
    loopUsePlaceholder: '改用本机占位',
    // The per-request account under the run's counts (§7.3): which opinion
    // each request was, what happened, how long it took, how many attempts,
    // and whether that failure can be retried or cannot.
    loopRequestsDetail: '逐条请求说明',
    loopRequestSource: '来源',
    loopRequestApprovalSpent: '已消耗批准',
    loopRequestApprovalKept: '批准未消耗',
    loopRequestNotRecorded: '本次运行未逐条记录请求。',
    loopRequestRetryableUnknown: '失败是否可重试未记录。',
    // The remedy the service's classification names, in the words a reader
    // acts on. The wire carries class names (`retry` / `settings` / `none`),
    // so the reader never has to know the enum.
    loopRequestAction: '下一步',
    loopRequestActionRetry: '重试这条意见',
    loopRequestActionSettings: '调整模型设置后再试',
    loopRequestActionNone: '无需处理',
    loopRequestOk: (attempts: number, elapsed: number): string =>
      `成功：尝试 ${attempts} 次，用时 ${elapsed} 秒。`,
    loopRequestRetryable: (attempts: number, elapsed: number): string =>
      `失败可重试：重试了 ${attempts} 次，用时 ${elapsed} 秒。`,
    loopRequestNotRetryable: (attempts: number, elapsed: number): string =>
      `失败不可重试：重试 ${attempts} 次均无果，用时 ${elapsed} 秒。`,
  },
  apply: {
    label: '应用并导出',
    // The phase the design's own eyebrow names, above the title.
    eyebrow: '阶段 5–6 · 应用与交付',
    measuring: '正在测量这一轮将写入的修改…',
    willWrite: (changes: number, paragraphs: number): string =>
      `将写入 ${changes} 处修改，涉及 ${paragraphs} 个段落。`,
    wrote: (changes: number, version: string): string =>
      `已写入 ${changes} 处修改，输出版本 ${version}。`,
    left: (
      pending: number,
      rejected: number,
      needsEvidence = 0,
      handovers = 0,
      handedOver = true,
    ): string => {
      const parts: string[] = []
      if (pending > 0) {
        parts.push(`${pending} 条意见未处理`)
      }
      if (needsEvidence > 0) {
        parts.push(`${needsEvidence} 条意见待补证据`)
      }
      if (rejected > 0) {
        parts.push(`${rejected} 条意见被拒绝`)
      }
      if (handovers > 0) {
        parts.push(`${handovers} 条${handedOver ? '已转交人工处理' : '将转交人工处理'}`)
      }
      return parts.length === 0 ? '' : `另有 ${parts.join('、')}。`
    },
    apply: '应用修改并生成交付物',
    applying: '正在写入…',
    cancel: '取消',
    applied: '已应用',
    notWritten: '未写入修改',
    noWrites: '未写入修改（0 处）。',
    cancelled:
      '本轮已取消：在发布检查点停止，未再发布任何内容。尚未使用的批准仍然有效，可以从头重新应用。',
    cancelAccepted: (accepted: boolean): string =>
      `已接受取消——将在本轮的下一个检查点生效${accepted ? '' : '（未被接受）'}。`,
    refused: '服务拒绝了这次应用：',
    previewRefused: '服务拒绝测量这一轮：',
    previewRefusedHead: '这一轮没有完成测量。',
    preview: '将写入',
    written: '已写入',
    showChanges: '查看修改',
    hideChanges: '收起改动',
    noChanges: '这一轮没有可写入的修改。',
    byteIdentical: '带批注稿与清洁稿均与原稿逐字节相同，本轮没有改动任何文稿内容。',
    handovers: '人工处理',
    handoversPending: (count: number): string => `${count} 条修改将转交人工处理`,
    handoversClosed: (count: number): string => `${count} 条修改已转交人工处理`,
    handoverTechnical: '技术详情',
    handoverReasonUnknown: '服务未说明原因，这条修改未写入，已转交人工处理。',
    handoverReasons: {
      date_not_iso_8601: '修改时间格式不符合文档要求，未写入。',
      part_outside_support_matrix: '修改指向暂不支持自动改写的文档部件，未写入。',
      package_outside_support_matrix:
        '文档包含宏、嵌入对象、绑定 customXml 等暂不支持自动改写的结构；为避免损坏文档，本轮没有改动文稿。',
      edit_changes_nothing: '修改前后的文字相同，没有需要写入的内容。',
      package_unreadable: '无法读取文档包，未写入。',
      paragraph_absent: '修改指向的段落不存在，未写入。',
      paragraph_holds_no_plain_run: '段落中没有可安全替换的普通文本，未写入。',
      text_not_located: '段落中找不到要替换的完整原文，未写入。',
      text_ambiguous: '要替换的原文出现多次，无法确定位置，未写入。',
      target_inside_unsupported_structure: '修改落在暂不支持改写的内容控件等结构内，未写入。',
    },
    paragraph: (index: number): string => `第 ${index} 段`,
    whole: '整条接受',
    part: '部分接受',
    backToReview: '回到审阅台处理其余意见',
    deliverables: '交付物',
    willProduce: '应用后将生成四份交付物：',
    hasProduced: '本轮已生成四份交付物：',
    hasProducedNoWrites: '本轮已生成四份交付物（未写入修改）：',
    // One change's body folds to eight lines past this many characters.
    expand: '展开整段',
    collapse: '收起整段',
    kinds: {
      marked: { name: '带批注稿', use: '保留每处修改的痕迹，供逐条核对。' },
      clean: { name: '清洁稿', use: '已应用全部修改的成稿。' },
      response_table: { name: '意见回复表', use: '逐条意见的回复。' },
      quality_report: { name: '质量报告', use: '这一轮的质量核对结果。' },
    },
    toGenerate: '待生成',
    toExport: '待导出',
    exported: '已导出',
    export: '导出',
    exportAgain: '再次导出',
    missing: (name: string): string => `服务没有返回${name}。`,
    bytes: (size: number): string => `${String(size).replace(/\B(?=(\d{3})+(?!\d))/g, ',')} 字节`,
    quality: '质量核对',
    qualityPending: '正在运行七项核对…',
    qualityFailed: '服务未应答质量核对：',
    qualityNote: '对本轮清单运行的七项核对；未通过的一项会列出使它未通过的事实。',
    checkPassed: '通过',
    checkFailed: '未通过',
    qualityChecks: {
      opinion_coverage: '意见覆盖检查',
      suggestion_correspondence: '建议与意见对应检查',
      edit_scope: '修改范围检查',
      evidence_complete: '证据补齐检查',
      response_table_consistency: '回复表一致性检查',
      report_binding: '报告绑定检查',
      edit_delivery: '修改写入检查',
    },
    opinion: (id: string): string => `意见 ${id}`,
    expected: (value: string): string => `应为 ${value}`,
    actual: (value: string): string => `实际为 ${value}`,
    // The delivery centre's note, in the interface's language. See
    // `review.dataSource` for why it lives in the table.
    exportTitle: '导出交付物',
    exportLeadApplied: '四份文件已准备好，按需导出。',
    exportLeadOriginal: '四份原文版本，按需导出。',
    resultWrittenMeta: '本轮结果 · 已写入修改',
    resultZeroMeta: (count: number): string =>
      count > 0 ? `应用阶段 · 需你手动改 ${count} 条` : '应用阶段 · 没改文稿',
    heroAppliedTitle: '文稿已改好，可以导出了',
    heroAppliedBody: '四份文件已生成，选一份导出或一次全部导出。',
    heroZeroTitle: '应用阶段：这次没改文稿（0 处）',
    heroZeroBody: (count: number): string =>
      `有 ${count} 条修改建议需要你手动改。系统没法安全地自动改动这份文稿，原文已保留。`,
    changedParagraphs: (count: number, paragraphs: readonly number[]): string =>
      paragraphs.length > 0
        ? `已改动 ${count} 处（第 ${paragraphs.join('、')} 段）`
        : `已改动 ${count} 处`,
    outputLabel: '输出',
    writtenCount: (count: number): string => `写入 ${count} 处`,
    manualCount: (count: number): string => `需你手动改 ${count} 条`,
    originalKept: '原文已保留',
    viewManual: (count: number): string => `查看需手动改的 ${count} 条`,
    viewChanges: (count: number): string => `查看改了什么（${count} 处）`,
    changesLabel: '本轮改动',
    expandFullChange: '展开完整改文',
    exportAll: '导出全部 4 份',
    deliverablesTitle: '四份交付物',
    deliverablesSubApplied: '选一份导出，或一次全部导出。',
    deliverablesSubOriginal: '本轮没改文稿，四份文件为原文版本。',
    zeroChip: '没改文稿',
    zeroCountChip: '没改文稿（0 处）',
    fileCountChip: '4 份',
    zeroUses: {
      marked: '原文版本，未改动文稿，供逐条核对。',
      clean: '原文版本，本轮没有改动任何内容。',
    },
    manualTitle: (count: number): string => `${count} 条修改需你手动改`,
    manualSub: '逐条查看原因；技术详情可按需展开。',
    manualChip: '需你手动改',
    reasonCode: '原因代码：',
    qualityAllPassedTitle: (total: number): string => `${total} 项质量检查全部通过`,
    qualityPassedSub: (total: number): string => `可以放心导出；点此查看 ${total} 项检查`,
    qualityPassedChip: (passed: number, total: number): string => `${passed}/${total} 通过`,
    qualityFailedTitle: (passed: number, total: number, failed: number): string =>
      `质量检查 ${passed}/${total} · ${failed} 项未通过`,
    qualityFailedSub: (failedNames: string, handovers: number): string =>
      handovers > 0
        ? `${failedNames}未通过，${handovers} 条修改需要你手动改`
        : `${failedNames}未通过，请查看失败详情`,
    qualityFailedChip: (passed: number, total: number, failed: number): string =>
      `${passed}/${total} · ${failed} 项未通过`,
    failureSummary: (count: number, reason: string): string =>
      `${count} 条修改未写入文稿：${reason}`,
    failureReasons: {
      package_outside_support_matrix:
        '文档包含宏、嵌入对象、绑定 customXml 等暂不支持自动改写的结构。',
    },
    failureUnknown: '服务未说明原因，这些修改没有写入文稿。',
    qualityTechnical: '技术详情（服务原话）',
    exportedToast: (name: string): string => `已导出：${name}`,
    exportAllToast: '已开始导出 4 份交付物',
    closeToast: '关闭提示',
    exportReadFailedTitle: '读取交付数据失败',
    exportReadFailedBody: '服务暂时不可用（HTTP 503），没有返回本轮交付物与质量核对。请稍后重试。',
    retry: '重试',
    retryDone: '已重新读取交付数据',
    exportDecodeFailed: '无法读取导出的文件：',
    dataSource: {
      refused: (
        project: string,
        version: string,
        sampleProject: string,
        sampleVersion: string,
      ): string =>
        `服务拒绝了本轮 ${project} / ${version} 的预览，因此本页不为这一轮绘制任何测量。` +
        `服务没有应答的面板取自样例轮次 ${sampleProject} / ${sampleVersion}。`,
      live: (project: string, version: string): string =>
        `实时数据：读自服务的 /review 路由，本轮为 ${project} / ${version}。`,
      namedButSample: (
        project: string,
        version: string,
        sampleProject: string,
        sampleVersion: string,
      ): string =>
        `样例数据：服务给出了轮次 ${project} / ${version}，服务尚未应答的面板取自样例轮次 ` +
        `${sampleProject} / ${sampleVersion}；导出按本轮的页面地址请求。`,
      sample: (project: string, version: string): string =>
        `样例数据：服务没有返回轮次，本页取自样例轮次 ${project} / ${version}。` +
        `在这里点击导出的文件是样例的字节。`,
    },
  },
  /**
   * The account surfaces' words: sign-in, sign-up, the verification code,
   * password recovery, the organization, the account screen, the chip and
   * the session-expiry notice.
   *
   * Flat, and keyed the way the approved design keys them
   * (`docs/design/accounts-ui-2026-12-10.md` section 13.2): a dotted key,
   * and a `{placeholder}` wherever a number or a name belongs to the
   * service. The product's own name is not here, because this table holds
   * the sentences a reader is shown and every one of them carries Han.
   */
  accounts: {
    'app.descriptor': '研究写作工作台',
    'signin.title': '登录',
    'signin.title.reauth': '重新登录',
    'signin.lead.first': '登录后进入你的项目和修订记录。',
    'signin.lead.returning': '这台设备记住了你的账号，输入密码继续。',
    'signin.lead.reauth': '重新登录后从刚才的位置继续。',
    'signin.field.account': '邮箱或手机号',
    'signin.field.password': '密码',
    'signin.action.show_password': '显示密码',
    'signin.action.hide_password': '隐藏密码',
    'signin.field.stay_signed_in': '在这台设备上保持登录（{days} 天）',
    'signin.action.change_account': '换一个账号',
    'signin.action.forgot_password': '忘记密码？',
    'signin.action.submit': '登录',
    'signin.action.submitting': '正在登录…',
    'signin.action.retry_in': '{seconds} 秒后可重试',
    'signin.action.checking': '正在检查登录状态…',
    'signin.error.account_required': '请输入邮箱或手机号。',
    'signin.error.password_required': '请输入密码。',
    'signin.error.credentials.title': '账号或密码不正确。',
    'signin.error.credentials.body': '请检查后重试。',
    'signin.error.rate_limited.title': '尝试次数过多。',
    'signin.error.rate_limited.body': '为保护账号，短时间内不能继续尝试。',
    'signin.error.unreachable.title': '无法连接到服务。',
    'signin.error.unreachable.body': '服务没有应答，请稍后重试。',
    'signin.notice.expired.title': '登录已过期。',
    'signin.notice.expired.body': '请重新登录以继续。',
    'signin.notice.signed_out': '你已退出登录。',
    'signin.notice.revoked': '密码已被修改，这次登录已失效。',
    'signin.notice.password_reset': '密码已重置，请登录。',
    'signin.footer.open_signup': '还没有账号？',
    'signin.action.create_account': '创建账号',
    'signin.action.join_with_code': '有邀请码？加入组织',
    'signin.footer.have_account': '已有账号？',
    'signin.footnote': '页面只与本域名通信，不加载第三方脚本和字体。',
    'gate.action.later': '稍后',
    'banner.expired': '登录已过期，内容暂时只读。',
    'banner.action.signin': '重新登录',
    'chip.expired': '登录已过期',
    'chip.signing_out': '正在退出…',
    'expiry.warning.title': '登录将在 {minutes} 分钟后过期。',
    'expiry.warning.body': '重新登录后，这个页面和未发送的内容都会保留。',
    'expiry.action.continue': '继续使用',
    'menu.aria': '账号菜单',
    'menu.account_settings': '账号设置',
    'menu.sign_out': '退出登录',
    'menu.sign_out_confirm': '有未发送的内容，仍要退出吗？',
    'menu.action.sign_out_confirm': '退出',
    'menu.action.cancel': '取消',
    'account.eyebrow': '账号',
    'account.title': '账号设置',
    'account.lead': '这里是你的名字、头像、组织和密码。',
    'account.action.back_to_project': '返回项目',
    'account.tab.identity': '身份',
    'account.tab.organization': '组织',
    'account.tab.password': '密码',
    'account.tab.session': '登录',
    'account.avatar.caption': '头像是显示名称的缩写，由系统生成。',
    'account.field.display_name': '显示名称',
    'account.field.display_name.help': '用于在项目和记录里标识你。1 到 40 个字符。',
    'account.action.save_name': '保存',
    'account.action.saving_name': '正在保存…',
    'account.status.name_saved': '显示名称已保存。',
    'account.error.name_required': '请输入显示名称。',
    'account.error.name_refused.title': '显示名称未保存。',
    'account.field.account_name': '邮箱或手机号',
    'account.field.account_name.note': '账号不能在这里修改。',
    'account.field.created_at': '创建于',
    'account.field.password_changed_at': '密码修改于',
    'account.organization.name': '组织名称',
    'account.organization.role': '你的角色',
    'account.organization.role.owner': '创建者',
    'account.organization.role.member': '成员',
    'account.organization.joined_at': '加入于',
    'account.organization.rule': '一个账号只能属于一个组织。',
    'account.field.current_password': '当前密码',
    'account.field.new_password': '新密码',
    'account.password.lead': '修改后，其他设备上的登录会退出，这台设备保持登录。',
    'account.password.help': '可以是一句话。',
    'account.password.rule.min': '至少 {min} 个字符',
    'account.password.rule.max': '不超过 {max} 个字符',
    'account.action.change_password': '修改密码',
    'account.action.changing_password': '正在修改…',
    'account.status.password_changed': '密码已修改，其他设备上的登录已退出。',
    'account.error.current_password_required': '请输入当前密码。',
    'account.error.new_password_required': '请输入新密码。',
    'account.error.current_password_wrong.title': '当前密码不正确。',
    'account.error.current_password_wrong.body': '请重新输入当前密码。',
    'account.error.password_same.title': '新密码不能与当前密码相同。',
    'account.error.password_same.body': '请换一个。',
    'account.error.unreachable.title': '无法连接到服务。',
    'account.error.unreachable.body': '服务没有应答，请稍后重试。',
    'account.session.current': '当前登录',
    'account.session.signed_in_at': '登录于 {time}',
    'account.action.sign_out': '退出登录',
    'signup.step.account': '账号',
    'signup.step.verify': '验证',
    'signup.step.organization': '组织',
    'signup.title.account': '创建账号',
    'signup.lead.account': '用邮箱或手机号注册，并设置密码。',
    'signup.action.next': '下一步',
    'signup.action.sending': '正在发送验证码…',
    'signup.error.account_required': '请输入邮箱或手机号。',
    'signup.title.verify': '输入验证码',
    'signup.lead.verify':
      '如果这个邮箱或手机号还没有注册，验证码已发送至 {destination}，{minutes} 分钟内有效。',
    'signup.action.change_account': '换一个邮箱或手机号',
    'signup.action.verify': '验证并创建账号',
    'signup.action.verifying': '正在验证…',
    'signup.title.organization': '你的组织',
    'signup.lead.organization': '创建一个组织，或用邀请码加入已有的组织。',
    'signup.choice.create': '创建组织',
    'signup.choice.join': '加入组织',
    'signup.field.organization_name': '组织名称',
    'signup.field.organization_name.help': '1 到 60 个字符。',
    'signup.error.organization_name_required': '请输入组织名称。',
    'signup.field.invite_code': '邀请码',
    'signup.error.invite_code_required': '请输入邀请码。',
    'signup.action.create_organization': '创建并进入',
    'signup.action.join_organization': '加入组织',
    'signup.action.join_confirm': '加入并进入',
    'signup.action.entering': '正在进入…',
    'signup.join.resolved': '将加入「{organization}」。',
    'signup.error.invite_code_invalid.title': '邀请码无效或已过期。',
    'signup.error.organization_name_refused.title': '组织未创建。',
    'code.field': '验证码',
    'code.channel.email': '邮箱',
    'code.channel.sms': '手机',
    'code.action.resend': '重新获取验证码',
    'code.action.resend_in': '{seconds} 秒后可重新获取',
    'code.notice.resent': '新的验证码已发送，之前的验证码已失效。',
    'code.error.required': '请输入验证码。',
    'code.error.invalid.title': '验证码不正确。',
    'code.error.invalid.body': '请检查后重试。',
    'code.error.expired.title': '验证码已过期。',
    'code.error.expired.body': '请重新获取验证码。',
    'code.error.attempts.title': '尝试次数过多。',
    'code.error.attempts.body': '这个验证码已失效，请重新获取。',
    'recover.step.request': '账号',
    'recover.step.reset': '重置',
    'recover.title.request': '找回密码',
    'recover.lead.request': '输入注册时用的邮箱或手机号，我们会发送验证码。',
    'recover.action.send': '获取验证码',
    'recover.title.reset': '重置密码',
    'recover.lead.reset': '如果账号存在，验证码已发送至 {destination}，{minutes} 分钟内有效。',
    'recover.action.reset': '重置密码',
    'recover.action.resetting': '正在重置…',
    'join.title': '加入组织',
    'join.lead': '这个邀请码属于「{organization}」。',
    'join.refused.title': '一个账号只能属于一个组织。',
    'join.refused.body': '你已在「{organization}」中，不能再加入其他组织。',
    'join.action.ok': '知道了',
  },
  /**
   * The account surfaces' added controls: organization invites, the session
   * tab's expiry and extension, the account menu's extra entries, and the
   * local-mode sharing note.
   */
  accountMore: {
    sharing:
      '同一组织内的成员共享该组织的工作区和项目。托管部署按组织隔离数据；本机模式只有一个本机工作区，这台电脑上的账号共用它。',
    menu: {
      organization: '组织与邀请',
      settings: '设置',
    },
    organization: {
      invitesTitle: '邀请成员',
      invitesLead: '创建邀请码，让新成员加入这个组织。',
      ownerOnly: '只有组织创建者可以创建和撤销邀请码。',
      role: '加入后的角色',
      expires: '有效期',
      expiresHours: (hours: number): string => `${hours} 小时`,
      expiresDays: (days: number): string => `${days} 天`,
      create: '创建邀请码',
      creating: '正在创建…',
      created: '新的邀请码',
      loading: '正在读取邀请码…',
      empty: '还没有邀请码。',
      expiresAt: (time: string): string => `到期 ${time}`,
      active: '有效',
      expired: '已过期',
      revoked: '已撤销',
      revoke: '撤销',
      revoking: '正在撤销…',
      revokedStatus: '邀请码已撤销。',
      failed: '邀请码操作未完成。',
      loadFailed: '邀请码列表暂不可用。',
    },
    session: {
      staySignedIn: '保持登录',
      staySignedInNo: '仅本次浏览会话，关闭浏览器后结束',
      idleExpiresAt: '闲置到期',
      absoluteExpiresAt: '最晚到期',
      extend: '延长登录',
      extending: '正在延长…',
      extended: '登录已延长。',
      extendFailed: '登录未能延长。',
    },
  },
  /**
   * The Skills library's words: the sidebar's styles group, the detail sheet,
   * the three pickers, the composer's style chip and the review desk's chip.
   * The library is fed by the operator: no surface here offers to distil.
   *
   * Flat, and keyed by surface (`skills.sidebar.*`, `skills.detail.*`), so a
   * surface that grows adds its key here rather than opening a second table.
   * The sentences are the design prototype's own
   * (`docs/design/skills-library-2026-12-10.md`). The vocabularies are the
   * service's English identifiers, kept as keys to the interface's words; a
   * label the maps in `skills/copy.ts` do not carry is drawn as the service
   * sent it, never hidden. The two sentences that name the product's
   * locality are the prototype's own and are not carried here: the interface
   * no longer says where the service runs or what leaves the machine.
   */
  /** The home's rail: what sits around the styles group. */
  home: {
    greeting: '你好。今天写哪一篇？',
    workspace: '工作区',
    newProject: '新建项目',
    projects: '项目',
    conversations: '对话',
    settings: '设置',
    openRail: '打开工作区导航',
    closeRail: '收起工作区导航',
    /** The three questions a reader can start from; a press fills the composer. */
    prompts: {
      summarise: '总结这篇的批注',
      undecided: '还有哪些意见没处理',
      draft: '帮我起草第 8 段的改写',
    },
    projectsTitle: '你的项目',
    /** The filter beside the heading: which cards are shown. */
    filter: {
      label: '筛选项目',
      all: '全部',
      review: '审阅中',
      applied: '已应用',
      not_written: '未写入修改',
      pending: '待导入',
      not_applied: '待应用',
      no_opinions: '无批注',
      unreadable: '无法读取',
    },
    paper: '论文',
    facts: {
      none: '还没有轮次',
      all: (count: number): string => `${count} 条意见 · 已全部处理`,
      waiting: (count: number, undecided: number): string =>
        `${count} 条意见 · ${undecided} 条待处理`,
      handover: (count: number, handovers: number): string =>
        `${count} 条意见 · ${handovers} 条待人工处理`,
      noOpinions: '0 条意见 · 没有批注',
      unreadable: '文件无法读取 · 没有可显示的正文',
    },
    recorded: (version: string, day: string): string => `${version} · ${day} 记录`,
    created: (day: string): string => `${day} 创建`,
    enterProject: '进入项目',
    projectsLoading: '正在读取项目…',
    projectsEmpty: '还没有项目。',
    /** The empty state: what would make a project, and the one way in. */
    emptyTitle: '这个工作区还没有论文项目。',
    emptyBody: '导入一篇文稿，就会出现第一个项目。',
    importFirst: '导入第一篇文稿',
    /** The heading over one workspace's cards, read out with the group's name. */
    workspaceTitle: (title: string): string => `工作区 ${title}`,
    /** A listed workspace that holds no project the filter shows. */
    workspaceEmpty: '这个工作区还没有项目。',
  },
  skills: {
    'sidebar.title': '风格',
    'sidebar.emptyTitle': '还没有风格。',
    'sidebar.emptyBody': '组织内的风格会出现在这里。',
    'sidebar.signedOutTitle': '风格库属于组织。',
    'sidebar.signedOutBody': '登录组织账号后，这里列出组织内的风格。',
    'sidebar.count': (papers: number, changes: number): string =>
      `${papers} 篇 · ${changes} 处修订`,
    'sidebar.archived': '已归档',
    'sidebar.loading': '正在读取风格…',
    'scope.own': '我的风格',
    'scope.groupOrganization': '组织内共享',
    'scope.organization': (name: string): string => `同事 ${name}`,
    'scope.listNote': '风格在本组织内共享：成员可以选用彼此的风格。',
    'scope.sheet': '这个风格来自组织内的另一位成员，可以用于当前这一轮。',
    'scope.pickerLegend': '我的风格 / 组织内共享',
    'scope.onlyOwn': '组织里的其他成员还没有风格。',
    'scope.onlyOrganization': '你还没有风格；下面是组织内共享的。',
    'detail.close': '关闭',
    'detail.loading': '正在读取风格…',
    'detail.notFound': '找不到这个风格，或它属于另一个组织。',
    'detail.rounds': (count: number): string => `${count} 轮使用`,
    'detail.status.active': '启用中',
    'detail.status.archived': '已归档',
    'detail.banner.archived': '已归档的风格不能再被选择，Agent 也不再参考它。记录和来源保留。',
    'detail.family.editKinds': '修订类型',
    'detail.family.editKindsUnit': '逐处修订',
    'detail.family.phrasingMoves': '措辞动作',
    'detail.family.phrasingMovesUnit': '按段落',
    'detail.family.decisionPatterns': '决策模式',
    'detail.family.decisionPatternsUnit': '按记录；前四项是评审裁决，后四项是链上的回应',
    'detail.stat.papers': '来源论文',
    'detail.stat.versions': '版本',
    'detail.stat.comments': '批注',
    'detail.stat.changes': '修订',
    'detail.stat.decisions': '决策',
    'detail.stat.edits': '应用编辑',
    'detail.provenance.label': '来源',
    'detail.provenance.changes': (count: number): string => `修订 ${count}`,
    'detail.provenance.comments': (count: number): string => `批注 ${count}`,
    'detail.provenance.decisions': (count: number): string => `决策 ${count}`,
    'detail.provenance.edits': (count: number): string => `应用编辑 ${count}`,
    'detail.provenance.note': '每个计数都能追到链上的行编号',
    'detail.history.title': '版本历史',
    'detail.history.actor': (role: string): string => `整理者 ${role}`,
    'detail.history.role.owner': '所有者',
    'detail.history.role.member': '成员',
    'detail.status.draft': '草稿',
    'detail.prompt.title': 'Agent 会读到的提示',
    'detail.prompt.archived': '已归档：Agent 不再读这份提示。',
    'detail.guard':
      '从导师批注过的论文里提炼的修订风格；代号是角色，不是人名。' +
      '风格只保存统计和来源编号，不保存论文原文，也不保存人名。',
    'detail.action.archive': '归档',
    'detail.action.archiving': '正在归档…',
    'detail.action.archiveNote': '归档后不能再被选择；记录和来源保留。',
    'detail.action.use': '用于当前这一轮',
    'detail.action.using': '正在选用…',
    'detail.action.useUnavailable': '还没有可以选用的轮次。',
    'detail.action.download': '下载',
    'detail.action.downloading': '正在下载…',
    'detail.footer.archivedNote': '已归档的风格不能再被选择。',
    'picker.title': '这一轮用哪种风格',
    'picker.importTitle': '这一轮用哪种风格？',
    'picker.importLead': '风格会写进 Agent 的提示里；以后可以在审阅台上更换。',
    'picker.fact': (papers: number, changes: number, version: number): string =>
      `${papers} 篇 · ${changes} 处修订 · v${version}`,
    'picker.notNow': '暂不选择',
    'picker.chooseLater': '以后再选',
    'picker.noActive': '还没有启用中的风格。',
    'picker.noRound': '还没有可以选用的轮次。',
    'picker.actsOn': (project: string): string =>
      `作用于「${project}」最新的一轮，与审阅台上的标签是同一个选择。`,
    'composer.placeholder': '问 Agent 任何关于你项目的问题…',
    'composer.send': '发送',
    'composer.sending': '正在发送…',
    'composer.style': '风格',
    'composer.styleWith': (name: string): string => `风格 ${name}`,
    'composer.styleLabel': '这一轮用哪种风格，打开选择',
    'composer.model.absent': '未配置模型',
    'composer.note': '发送后，Agent 会在授权后回答；你的问题始终会被记下。',
    'composer.you': '你',
    'composer.agent': 'Agent 的回复',
    'composer.withSkill': (name: string, version: number): string =>
      `这一轮带上了风格 ${name}（v${version}）。`,
    'composer.withoutSkill': '这一轮没有带风格。',
    'composer.refusal.noProvider': '这个工作区没有接入可以对话的模型，所以这次没有回答。',
    'composer.refusal.noModel': '这一轮没有选定模型，所以没有回答。',
    'composer.refusal.unresolvedModel': '这一轮选定的模型不在工作区的模型列表里，所以没有回答。',
    'composer.refusal.approvalMissing': '这次发送没有得到获批的授权，所以没有回答。',
    'composer.refusal.noConsent': '工作区还没有授权把问题发给模型，所以没有回答。',
    'composer.refusal.empty': '模型没有给出可以读的内容，所以这次没有回答。',
    'composer.refusal.unknown': (reason: string): string => `这次没有回答（${reason}）。`,
    'composer.refusal.deferred': '这一轮只记下了你的问题，回复暂缓。',
    'composer.refusal.timeout': '模型在限定时间内没有回答，可以重试。',
    'composer.refusal.transport': '连接模型时出错，可以重试。',
    'composer.refusal.cancelled': '这次回答已取消，可以重试。',
    'composer.job.running': 'Agent 正在回答…',
    'composer.job.elapsed': (seconds: number): string => `已等待 ${seconds} 秒`,
    'composer.job.cancel': '取消',
    'composer.job.cancelling': '正在取消…',
    'composer.job.failed': '这次回答没有完成。',
    'composer.job.cancelled': '这次回答已取消。',
    'composer.job.retry': '重试',
    'composer.job.retrying': '正在重试…',
    'desk.chip': (name: string): string => `风格 ${name}`,
    'desk.label': (name: string): string => `${name}，打开风格详情`,
    'editKind.insert': '插入',
    'editKind.delete': '删除',
    'editKind.move': '移动',
    'phrasingMove.add': '增加',
    'phrasingMove.cut': '删减',
    'phrasingMove.compress': '压缩',
    'phrasingMove.expand': '扩写',
    'phrasingMove.reword': '改写',
    'phrasingMove.reorder': '调序',
    'decisionPattern.verdict_accepted': '接受',
    'decisionPattern.verdict_partly_accepted': '部分接受',
    'decisionPattern.verdict_rejected': '拒绝',
    'decisionPattern.verdict_pending': '未决',
    'decisionPattern.response_addressed': '已回应',
    'decisionPattern.response_partially_addressed': '部分回应',
    'decisionPattern.response_not_addressed': '未回应',
    'decisionPattern.response_pending': '待定',
    'decisionPattern.undecided': '未记录',
  },
} as const

/**
 * The words the reused panels draw: one shape, two tables.
 *
 * **How the two tables are keyed.** `PANELS` (Chinese) and `PANELS_EN`
 * (English) are both annotated `PanelWords`, so the shape is written once
 * and each table is checked against it: a key the English table lacks is a
 * compile error, and so is a key it carries that the Chinese table does
 * not. A panel asks for the table it should draw with `usePanelWords()`,
 * which reads `data-english` on the document root — so the choice the
 * settings popover writes takes effect on the panels that are mounted,
 * without a reload, and no panel holds a language of its own.
 *
 * **Which is the default.** Chinese. English is the optional second layer
 * (ui-spec §3.3), and the four screens of steps 1–7 do not have one: their
 * words are `TEXT`, and they stay Chinese whichever way the switch stands.
 *
 * **What is quoted, not translated.** A refusal in the service's own words
 * is drawn as it arrives in both modes: the `reason` and the `message` a
 * route answered with, the schema's own `loc` and `msg` lines, and the
 * first-pass notice the report renderer wrote. The labels around them —
 * "the service refused that", "this panel did not send that" — are the
 * panels' own and are translated. So are the panels' own refusals, which
 * are the panel's sentences about a request that never left the page.
 *
 * **What else stays as the service wrote it.** Identifiers, hashes, version
 * ids, route names, and the closed vocabularies a route answers with — a
 * step's `status`, an approval's `state`, an issue's `severity`, the
 * figure's missing-cell policy — are values, not sentences, and are shown
 * as they are.
 */
export interface PanelWords {
  frame: {
    didNotAnswer: string
    reading: string
  }
  preview: {
    of: (path: string) => string
    open: (path: string) => string
  }
  events: {
    title: string
    note: string
    connecting: string
    liveNone: string
    live: (first: number, last: number, count: number) => string
    describe: (type: string) => string
    details: string
    transition: (from: string, to: string) => string
    when: (at: string) => string
    interrupted: (attempt: number, message: string) => string
    resumingFromStart: string
    resumingAfter: (last: number) => string
    disconnected: (attempt: number, message: string) => string
    noneBeforeLost: string
    stillShown: (count: number, last: number) => string
    reconnect: string
    noEvent: string
  }
  approval: {
    title: string
    nothingWaiting: string
    capability: (id: string) => string
    explain: (id: string) => string
    state: (state: string) => string
    details: string
    resource: (key: string) => string
    approvalId: (id: string) => string
    argumentsDigest: (digest: string) => string
    expires: (at: string) => string
    grant: string
    alreadyAnswered: string
  }
  artefacts: {
    title: string
    note: string
    nothing: string
    sha256: (hash: string) => string
    bytes: (size: number) => string
    revision: (revision: number) => string
    madeBy: (producer: string, id: string) => string
  }
  versionSelect: {
    title: string
    note: string
    noReport: string
    revision: (revision: number) => string
    shown: string
    show: string
    files: (count: number) => string
    sha256: (hash: string) => string
    previewLabel: (revision: number, path: string) => string
  }
  revisions: {
    title: string
    note: string
    nothing: string
    revision: (revision: number) => string
    sha256: (hash: string) => string
    bytes: (size: number) => string
    made: (at: string) => string
  }
  review: {
    title: string
    unparsed: (receiptId: string) => string
    notReviewed: string
    needsEvidence: (verdict: string) => string
    location: (state: string, anchor: string) => string
    locationParagraph: (state: string, anchor: string, paragraph: number) => string
    by: (operator: string) => string
    unresolved: (reason: string, detail: string) => string
    handedTo: (reason: string, handover: string) => string
    binding: string
    inputOutput: (input: string, output: string) => string
    markedDraft: (receiptId: string) => string
    cleanDraft: (receiptId: string) => string
    noUnresolved: string
    unresolvedCount: (count: number) => string
    dossierManifest: string
    binds: (path: string) => string
  }
  evidence: {
    title: string
    note: string
    declaredStage: string
    stageIs: string
    noEvidenceStage: string
    runtimeStages: string
    attempt: (attempt: number) => string
    refused: string
    noRender: string
    gateVerdict: string
    gateSubject: string
    passed: string
    didNotPass: string
    gateOver: (count: number) => string
    judged: string
    unjudged: string
    findings: string
    none: string
  }
  figure: {
    title: string
    note: string
    noMaterial: string
    material: string
    chooseSource: string
    sourceRoot: string
    columns: string
    firstRow: string
    lastRow: string
    missingCells: string
    operator: string
    recipe: string
    parameters: string
    asking: string
    askForConsent: string
    drawing: string
    drawTheFigure: string
    pendingBefore: string
    pendingAfter: string
    refused: string
    noFigure: string
    derivation: (path: string) => string
    notJson: (error: string) => string
    notObject: string
    carriesSelection: string
    nameColumn: string
    rowsWhole: string
    askFirst: string
    recipeReady: (path: string) => string
    recipeMissing: (path: string) => string
    recipeUnreadable: (path: string) => string
    recipeInvalid: (path: string, detail: string) => string
    recipeTemplate: string
    approvalStillValid: string
    approvalSpent: string
    approvalChanged: string
  }
  plan: {
    title: string
    note: (skill: string, digest: string) => string
  }
  steps: {
    title: string
    note: string
    attempt: (attempt: number) => string
    run: (run: string) => string
  }
  sources: {
    title: string
    note: string
    anchorKey: (key: string) => string
    path: (path: string) => string
    sha256: (hash: string) => string
    bytes: (size: number) => string
    readability: (readability: string) => string
  }
  records: {
    title: string
    note: string
    nothing: string
    record: (id: string) => string
    writtenBy: (id: string) => string
    status: (status: string) => string
    kind: (kind: string) => string
    text: (text: string) => string
  }
  interrupted: {
    title: string
    note: string
    receiptLabel: string
    ask: string
    notAsked: string
    status: string
    noInterruption: (receipt: string) => string
    serviceSays: string
    operation: (id: string) => string
    importReceipt: (id: string) => string
    copyKey: (key: string) => string
    publicationKey: (key: string) => string
    manifestKey: (key: string) => string
    publicationArtifact: (id: string) => string
    importArtifact: (id: string) => string
    edited: (hash: string) => string
  }
}

/** The reused panels' words, in Chinese: what a reader sees by default. */

/** What each service event means, in the reader's words. */
const EVENT_PHRASES_ZH: Record<string, string> = {
  task_created: '任务已建立',
  task_revised: '任务已修改',
  run_started: '运行已开始',
  run_paused: '运行已暂停',
  run_resumed: '运行已继续',
  run_finished: '运行已结束',
  stage_entered: '进入下一阶段',
  stage_completed: '阶段已完成',
  stage_blocked: '阶段被卡住，等待处理',
  operation_intent: '准备执行一项操作',
  operation_awaiting_approval: '操作在等你批准',
  operation_denied: '操作未获批准，没有执行',
  operation_attempted: '开始执行操作',
  operation_confirmed: '操作已确认完成',
  operation_failed: '操作失败',
  operation_uncertain: '操作结果尚不确定',
  operation_reconciled: '已核对操作结果',
  approval_requested: '服务请求你的批准',
  approval_granted: '你已批准这项请求',
  approval_denied: '这项请求被拒绝',
  approval_expired: '这项请求已过期',
  approval_consumed: '已批准的请求被使用',
  checkpoint_created: '保存了一个检查点',
  artifact_recorded: '记录了一份产物',
  source_changed: '材料来源已更新',
  source_removed: '材料来源已移除',
  outbound_consent_requested: '请求你同意把内容发给外部服务',
  feedback_recorded: '记录了一条意见',
  edit_action_recorded: '记录了一条修改建议',
  response_recorded: '记录了一条回应',
  followup_assessed: '评估了后续处理',
  model_exchanged: '与模型进行了一次交换',
  refusal_recorded: '记录了一次拒绝',
  role_abstention_recorded: '记录了一次不参与决定',
  role_run_recorded: '记录了一次角色运行',
}

const EVENT_PHRASES_EN: Record<string, string> = {
  task_created: 'Task created',
  task_revised: 'Task revised',
  run_started: 'Run started',
  run_paused: 'Run paused',
  run_resumed: 'Run resumed',
  run_finished: 'Run finished',
  stage_entered: 'Entered the next stage',
  stage_completed: 'Stage completed',
  stage_blocked: 'Stage blocked, waiting for action',
  operation_intent: 'Preparing an operation',
  operation_awaiting_approval: 'An operation is waiting for your approval',
  operation_denied: 'Operation denied and not run',
  operation_attempted: 'Operation attempted',
  operation_confirmed: 'Operation confirmed',
  operation_failed: 'Operation failed',
  operation_uncertain: 'Operation outcome is uncertain',
  operation_reconciled: 'Operation reconciled',
  approval_requested: 'The service asks for your approval',
  approval_granted: 'You granted the request',
  approval_denied: 'Request denied',
  approval_expired: 'Request expired',
  approval_consumed: 'The approved request was used',
  checkpoint_created: 'A checkpoint was saved',
  artifact_recorded: 'An artefact was recorded',
  source_changed: 'Material source changed',
  source_removed: 'Material source removed',
  outbound_consent_requested: 'Consent requested to send content out',
  feedback_recorded: 'Feedback recorded',
  edit_action_recorded: 'Suggested edit recorded',
  response_recorded: 'Response recorded',
  followup_assessed: 'Follow-up assessed',
  model_exchanged: 'A model exchange was recorded',
  refusal_recorded: 'A refusal was recorded',
  role_abstention_recorded: 'A role abstained',
  role_run_recorded: 'A role run was recorded',
}

function describeEventZh(type: string): string {
  return EVENT_PHRASES_ZH[type] ?? '服务记录了一次状态更新'
}

function describeEventEn(type: string): string {
  return EVENT_PHRASES_EN[type] ?? 'Service state update'
}

const CAPABILITY_PHRASES_ZH: Record<string, string> = {
  'fs.read': '读取文件',
  'fs.list': '查看目录',
  'fs.write': '写入文件',
  'fs.delete': '删除文件',
  'source.read': '读取材料',
  'source.inventory': '清点材料',
  'retrieval.query': '检索材料',
  'analysis.run': '运行分析',
  'artifact.write': '写入产物',
  'report.render': '生成报告',
  'model.request': '请模型处理一次请求',
}

const CAPABILITY_PHRASES_EN: Record<string, string> = {
  'fs.read': 'Read a file',
  'fs.list': 'List a folder',
  'fs.write': 'Write a file',
  'fs.delete': 'Delete a file',
  'source.read': 'Read material',
  'source.inventory': 'Take stock of material',
  'retrieval.query': 'Search material',
  'analysis.run': 'Run an analysis',
  'artifact.write': 'Write an artefact',
  'report.render': 'Render a report',
  'model.request': 'Ask a model to handle one request',
}

const CAPABILITY_EXPLAIN_ZH: Record<string, string> = {
  'model.request': '批准后，服务会把这一轮的内容交给已授权的外部模型处理。',
  'source.read': '批准后，服务会读取这份材料的内容。',
  'source.inventory': '批准后，服务会清点这份材料里有哪些文件。',
  'retrieval.query': '批准后，服务会在材料里检索相关内容。',
  'analysis.run': '批准后，服务会对材料运行一次分析。',
  'artifact.write': '批准后，服务会写入一份产物。',
  'report.render': '批准后，服务会生成一份报告。',
  'fs.read': '批准后，服务会读取这个文件。',
  'fs.list': '批准后，服务会查看这个目录。',
  'fs.write': '批准后，服务会写入这个文件。',
  'fs.delete': '批准后，服务会删除这个文件。',
}

const CAPABILITY_EXPLAIN_EN: Record<string, string> = {
  'model.request': 'When granted, the service sends this round to the authorised model.',
  'source.read': 'When granted, the service reads the contents of this material.',
  'source.inventory': 'When granted, the service lists the files in this material.',
  'retrieval.query': 'When granted, the service searches the material.',
  'analysis.run': 'When granted, the service runs an analysis over the material.',
  'artifact.write': 'When granted, the service writes an artefact.',
  'report.render': 'When granted, the service renders a report.',
  'fs.read': 'When granted, the service reads this file.',
  'fs.list': 'When granted, the service lists this folder.',
  'fs.write': 'When granted, the service writes this file.',
  'fs.delete': 'When granted, the service deletes this file.',
}

function capabilityNameZh(id: string): string {
  return CAPABILITY_PHRASES_ZH[id] ?? '一项需要你确认的操作'
}

function capabilityNameEn(id: string): string {
  return CAPABILITY_PHRASES_EN[id] ?? 'An operation needing your confirmation'
}

function capabilityExplainZh(id: string): string {
  return CAPABILITY_EXPLAIN_ZH[id] ?? '批准后，服务会执行这项操作。'
}

function capabilityExplainEn(id: string): string {
  return CAPABILITY_EXPLAIN_EN[id] ?? 'When granted, the service performs this operation.'
}

function approvalStateZh(state: string): string {
  switch (state) {
    case 'pending':
      return '等待你批准'
    case 'granted':
      return '已批准'
    case 'consumed':
      return '已使用'
    case 'denied':
      return '已拒绝'
    case 'expired':
      return '已过期'
    default:
      return '状态未知'
  }
}

function approvalStateEn(state: string): string {
  switch (state) {
    case 'pending':
      return 'waiting for your approval'
    case 'granted':
      return 'granted'
    case 'consumed':
      return 'used'
    case 'denied':
      return 'denied'
    case 'expired':
      return 'expired'
    default:
      return 'unknown state'
  }
}

export const PANELS: PanelWords = {
  frame: {
    didNotAnswer: '服务未应答这一项：',
    reading: '正在读取…',
  },
  preview: {
    of: (path) => `预览：${path}`,
    open: (path) => `打开 ${path}`,
  },
  events: {
    title: '事件',
    note: '服务对本次任务经过的自主记述，从它的事件流读出。事件流只携带事件，从不携带命令，所以重新连接只会请求漏掉的内容，不能要求做任何事。',
    connecting: '正在连接事件流…',
    liveNone: '事件流已连接；服务尚未为本任务发送任何事件。',
    live: (first, last, count) =>
      `事件流已连接；本页显示最近 ${count} 条事件（#${first} 至 #${last}）。`,
    describe: (type) => describeEventZh(type),
    details: '查看原始记录',
    transition: (from, to) => `状态迁移：${from} → ${to}`,
    when: (at) => `时间 ${at}`,
    interrupted: (attempt, message) => `事件流中断（第 ${attempt} 次尝试）：${message} `,
    resumingFromStart: '从头开始续读日志。',
    resumingAfter: (last) => `从事件 #${last} 之后续读。`,
    disconnected: (attempt, message) => `事件流在 ${attempt} 次尝试后断开：${message} `,
    noneBeforeLost: '断开前没有读到任何事件。',
    stillShown: (count, last) => `读到的 ${count} 条事件（至 #${last}）仍然显示，列表不再更新。`,
    reconnect: '重新连接',
    noEvent: '服务尚未报告本任务的任何事件。',
  },
  approval: {
    title: '审批',
    nothingWaiting: '没有待答复的请求。',
    capability: (id) => capabilityNameZh(id),
    explain: (id) => capabilityExplainZh(id),
    state: (state) => approvalStateZh(state),
    details: '查看原始记录',
    resource: (key) => `材料地址 ${key}`,
    approvalId: (id) => `请求编号 ${id}`,
    argumentsDigest: (digest) => `参数摘要 ${digest}`,
    expires: (at) => `到期 ${at}`,
    grant: '批准',
    alreadyAnswered: '已答复',
  },
  artefacts: {
    title: '产物',
    note: '本任务已产出的内容。预览显示的是产物自身的字节，由服务提供。',
    nothing: '尚未产出任何内容。',
    sha256: (hash) => `sha256 ${hash}`,
    bytes: (size) => `${size} 字节`,
    revision: (revision) => `修订 ${revision}`,
    madeBy: (producer, id) => `由 ${producer} ${id} 产出`,
  },
  versionSelect: {
    title: '版本选择',
    note: '报告的各个修订，按服务持有的回执逐一列出。选择其中一个只改变本页显示的内容；服务自身不保存「当前版本」，选择不会写入任何内容。',
    noReport: '本任务尚未产出报告。',
    revision: (revision) => `修订 ${revision}`,
    shown: '当前显示',
    show: '显示',
    files: (count) => `${count} 个文件`,
    sha256: (hash) => `sha256 ${hash}`,
    previewLabel: (revision, path) => `修订 ${revision}：${path}`,
  },
  revisions: {
    title: '修订历史',
    note: '每个路径经历了什么。每次重新渲染都是一个新修订；早先的修订不会被改动。',
    nothing: '尚未产出任何内容。',
    revision: (revision) => `修订 ${revision}`,
    sha256: (hash) => `sha256 ${hash}`,
    bytes: (size) => `${size} 字节`,
    made: (at) => `生成于 ${at}`,
  },
  review: {
    title: '绑定审阅',
    unparsed: (receiptId) =>
      `位于 ${receiptId} 的档案清单无法解析为一份清单。绑定的记录就是该回执的字节，本面板不另行转述。`,
    notReviewed: '未审阅',
    needsEvidence: (verdict) => `${verdict} — 待补证据`,
    location: (state, anchor) => `${state}（锚点 ${anchor}）`,
    locationParagraph: (state, anchor, paragraph) =>
      `${state}（锚点 ${anchor}，第 ${paragraph} 段）`,
    by: (operator) => `，审阅人 ${operator}`,
    unresolved: (reason, detail) => `未解决 — ${reason}：${detail}`,
    handedTo: (reason, handover) => `已转交人工 — ${reason}：${handover}`,
    binding: '绑定',
    inputOutput: (input, output) => `输入 ${input} → 输出 ${output}`,
    markedDraft: (receiptId) => `带批注稿 ${receiptId}`,
    cleanDraft: (receiptId) => `清洁稿 ${receiptId}`,
    noUnresolved: '没有未解决的意见：本轮每条有依据的意见都已答复。',
    unresolvedCount: (count) =>
      `${count} 条意见作为明确的任务保留未解决——上方的各行写明了还欠什么。`,
    dossierManifest: '档案清单',
    binds: (path) => `绑定 ${path}`,
  },
  evidence: {
    title: '依据',
    note: '本任务依据工作的现状：声明的工作流在依据阶段走到了哪一步，以及运行时名为 evidence 的阶段记录了什么。',
    declaredStage: '声明的阶段',
    stageIs: '状态为',
    noEvidenceStage: '声明的工作流没有依据阶段。',
    runtimeStages: '运行时名为 evidence 的阶段',
    attempt: (attempt) => `第 ${attempt} 次尝试`,
    refused: '上一次渲染报告被拒绝，因此原因就是服务自己的那句话，没有判定被送达。',
    noRender: '本页尚未渲染过报告，因此没有可显示的关卡判定。',
    gateVerdict: '关卡对上一份报告的判定',
    gateSubject: '依据关卡',
    passed: '通过',
    didNotPass: '未通过',
    gateOver: (count) => `，共 ${count} 条记录。`,
    judged: '已判定',
    unjudged: '未判定',
    findings: '发现',
    none: '（无）',
  },
  figure: {
    title: '图表',
    note: '图表是一个同意问题加一次运行：先询问，在审批面板里批准，再绘制。批准覆盖素材、算子、参数以及配方的路径。',
    noMaterial: '本任务没有绑定任何素材。',
    material: '素材',
    chooseSource: '选择素材',
    sourceRoot: '素材根',
    columns: '列',
    firstRow: '起始行',
    lastRow: '结束行',
    missingCells: '缺失单元格',
    operator: '算子',
    recipe: '配方',
    parameters: '算子参数（JSON，不含 selection）',
    asking: '正在询问…',
    askForConsent: '请求同意',
    drawing: '正在绘制…',
    drawTheFigure: '绘制图表',
    pendingBefore: '批准',
    pendingAfter: '正在等待答复。请在审批面板里批准，然后绘制。',
    refused: '服务拒绝了这次请求：',
    noFigure: '— 没有图表（算子的结果不是图表）',
    derivation: (path) => `推导过程记录在 ${path} 中。`,
    notJson: (error) => `算子参数不是 JSON：${error}`,
    notObject: '算子参数必须是一个 JSON 对象',
    carriesSelection: '参数里不能带 selection：它由上面的字段给出',
    nameColumn: '至少填写一列',
    rowsWhole: '行号必须是整数，起始行至少为 1，结束行不小于起始行',
    askFirst: '请先请求同意：图表在批准之下才能运行',
    recipeReady: (path) => `配方 ${path} 可读。`,
    recipeMissing: (path) =>
      `配方 ${path} 不存在。请在工作区根目录创建这个文件，或把“配方”改为已有路径；下面是合法示例。`,
    recipeUnreadable: (path) =>
      `配方 ${path} 无法读取。请确认它是工作区内的可读文件；下面是合法示例。`,
    recipeInvalid: (path, detail) =>
      `配方 ${path} 不是本构建可读取的图表配方：${detail}。请按下面示例修正。`,
    recipeTemplate: '合法配方示例',
    approvalStillValid: '批准仍然有效：修正配方或环境后可再次点击“绘制图表”，无需重新请求同意。',
    approvalSpent: '这次批准已被使用或失效，请重新请求同意后再绘制。',
    approvalChanged: '配方路径或请求参数已变更，请重新请求同意后再绘制。',
  },
  plan: {
    title: '计划',
    note: (skill, digest) =>
      `由 ${skill} 声明（摘要 ${digest}）。这是声明，不是记录：实际运行了什么在「步骤」里。`,
  },
  steps: {
    title: '步骤',
    note: '实际运行了什么。每个步骤属于一次运行，以及那次运行的第几次尝试。',
    attempt: (attempt) => `第 ${attempt} 次尝试`,
    run: (run) => `运行 ${run}`,
  },
  sources: {
    title: '素材锚点',
    note: '本任务绑定的素材。任务按内容哈希绑定，而不是按路径：路径会移动，内容哈希不会。',
    anchorKey: (key) => `锚点键 ${key}`,
    path: (path) => `路径 ${path}`,
    sha256: (hash) => `sha256 ${hash}`,
    bytes: (size) => `${size} 字节`,
    readability: (readability) => `可读性 ${readability}`,
  },
  records: {
    title: '证据台账',
    note: '账本持有的每一条记录，以及每条记录是谁的话。报告可以引用本人的记录，不能引用模型的提案：服务把提案作为「曾如此主张」的记录保留。',
    nothing: '这本台账里没有记录。',
    record: (id) => `记录 ${id}`,
    writtenBy: (id) => `由 ${id} 写下`,
    status: (status) => `状态 ${status}`,
    kind: (kind) => `种类 ${kind}`,
    text: (text) => `文本 ${text}`,
  },
  interrupted: {
    title: '中断的发布',
    note: '一次崩溃留下的、无法确认是否落地的发布。服务按循环的 import receipt 查一次：中断的发布属于开启它的那个循环，而循环由它的 import receipt 命名。',
    receiptLabel: '循环的 import receipt',
    ask: '查这一次发布',
    notAsked:
      '还没有命名循环的 receipt。填一个 import receipt，服务会回答这个循环有没有中断的发布。',
    status: '中断：记录无法说明这次发布是否已经落地。',
    noInterruption: (receipt) =>
      `这个 receipt（${receipt}）没有中断的发布：循环是安静的，或者这个 receipt 不被记录持有。`,
    serviceSays: '服务说：',
    operation: (id) => `操作 ${id}`,
    importReceipt: (id) => `导入 receipt ${id}`,
    copyKey: (key) => `复制的路径 ${key}`,
    publicationKey: (key) => `发布的路径 ${key}`,
    manifestKey: (key) => `清单的路径 ${key}`,
    publicationArtifact: (id) => `发布产物 ${id}`,
    importArtifact: (id) => `导入产物 ${id}`,
    edited: (hash) => `编辑后的字节 sha256 ${hash}`,
  },
}

/**
 * The reused panels' words, in English: the optional second layer.
 *
 * **These are the panels' own sentences, moved here unchanged.** Every
 * string below is the one the panel drew before step 8, so the panels'
 * tests — which read the English layer — hold the English table the way
 * they held the literals.
 */
export const PANELS_EN: PanelWords = {
  frame: {
    didNotAnswer: 'The service did not answer this: ',
    reading: 'Reading…',
  },
  preview: {
    of: (path) => `Preview of ${path}`,
    open: (path) => `Open ${path}`,
  },
  events: {
    title: 'Events',
    note: 'The service’s own account of what happened to this task, read from its event stream. The stream carries events and never commands, so a reconnect asks for what it missed and cannot ask for anything to be done.',
    connecting: 'Connecting to the event stream…',
    liveNone: 'The event stream is live; the service has sent no event for this task yet.',
    live: (first, last, count) =>
      `The event stream is live; this page shows the latest ${count} events (#${first} to #${last}).`,
    describe: (type) => describeEventEn(type),
    details: 'Show the raw record',
    transition: (from, to) => `State change: ${from} → ${to}`,
    when: (at) => `at ${at}`,
    interrupted: (attempt, message) =>
      `The event stream was interrupted (attempt ${attempt}): ${message} `,
    resumingFromStart: 'Resuming from the beginning of the log.',
    resumingAfter: (last) => `Resuming after event #${last}.`,
    disconnected: (attempt, message) =>
      `The event stream is disconnected after ${attempt} attempts: ${message} `,
    noneBeforeLost: 'No event was read before the connection was lost.',
    stillShown: (count, last) =>
      `The ${count} event(s) read up to #${last} are still shown, and the list is not being updated.`,
    reconnect: 'Reconnect',
    noEvent: 'The service has reported no event for this task.',
  },
  approval: {
    title: 'Approval',
    nothingWaiting: 'Nothing is waiting on an answer.',
    capability: (id) => capabilityNameEn(id),
    explain: (id) => capabilityExplainEn(id),
    state: (state) => approvalStateEn(state),
    details: 'Show the raw record',
    resource: (key) => `resource address ${key}`,
    approvalId: (id) => `request id ${id}`,
    argumentsDigest: (digest) => `arguments digest ${digest}`,
    expires: (at) => `expires ${at}`,
    grant: 'Grant',
    alreadyAnswered: 'Already answered',
  },
  artefacts: {
    title: 'Artefacts',
    note: 'What this task has produced. The preview is the artefact’s own bytes, served by the service.',
    nothing: 'Nothing has been produced yet.',
    sha256: (hash) => `sha256 ${hash}`,
    bytes: (size) => `${size} bytes`,
    revision: (revision) => `revision ${revision}`,
    madeBy: (producer, id) => `made by ${producer} ${id}`,
  },
  versionSelect: {
    title: 'Version select',
    note: 'The report’s revisions, each listed by the receipts the service holds. Choosing one changes what this page shows; the service holds no “current version” of its own, and nothing is written by choosing.',
    noReport: 'The task has produced no report yet.',
    revision: (revision) => `revision ${revision}`,
    shown: 'shown',
    show: 'Show',
    files: (count) => `${count} file${count === 1 ? '' : 's'}`,
    sha256: (hash) => `sha256 ${hash}`,
    previewLabel: (revision, path) => `Revision ${revision}: ${path}`,
  },
  revisions: {
    title: 'Revisions',
    note: 'What each path has been through. A re-rendering is a new revision; an earlier revision is never altered.',
    nothing: 'Nothing has been produced yet.',
    revision: (revision) => `revision ${revision}`,
    sha256: (hash) => `sha256 ${hash}`,
    bytes: (size) => `${size} bytes`,
    made: (at) => `made ${at}`,
  },
  review: {
    title: 'Binding review',
    unparsed: (receiptId) =>
      `The dossier manifest at ${receiptId} did not parse as one. The binding's record is that receipt's bytes, and this panel draws no second spelling of them.`,
    notReviewed: 'not reviewed',
    needsEvidence: (verdict) => `${verdict} — needs evidence`,
    location: (state, anchor) => `${state} (anchor ${anchor})`,
    locationParagraph: (state, anchor, paragraph) =>
      `${state} (anchor ${anchor}, paragraph ${paragraph})`,
    by: (operator) => `, by ${operator}`,
    unresolved: (reason, detail) => `unresolved — ${reason}: ${detail}`,
    handedTo: (reason, handover) => `handed to a person — ${reason}: ${handover}`,
    binding: 'Binding',
    inputOutput: (input, output) => `input ${input} → output ${output}`,
    markedDraft: (receiptId) => `marked draft ${receiptId}`,
    cleanDraft: (receiptId) => `clean draft ${receiptId}`,
    noUnresolved: 'No unresolved opinions: every supported opinion is answered in this round.',
    unresolvedCount: (count) =>
      `${count} opinion(s) stay unresolved as explicit tasks — the rows above name what is owed.`,
    dossierManifest: 'Dossier manifest',
    binds: (path) => `binds ${path}`,
  },
  evidence: {
    title: 'Evidence',
    note: 'The status of the task’s evidence work: how far the declared workflow has got through its evidence stage, and what the runtime stages named evidence recorded.',
    declaredStage: 'Declared stage',
    stageIs: 'is',
    noEvidenceStage: 'The declared workflow has no evidence stage.',
    runtimeStages: 'Runtime stages named evidence',
    attempt: (attempt) => `attempt ${attempt}`,
    refused:
      'The last report render was refused, so the service’s own sentence is the reason and no verdict was sent.',
    noRender:
      'No report has been rendered from this page yet, so there is no gate verdict to show.',
    gateVerdict: 'The gate’s verdict on the last report',
    gateSubject: 'The evidence gate',
    passed: 'passed',
    didNotPass: 'did not pass',
    gateOver: (count) => `over ${count} record(s).`,
    judged: 'judged',
    unjudged: 'unjudged',
    findings: 'findings',
    none: '(none)',
  },
  figure: {
    title: 'Figure',
    note: 'A figure is a consent question and a run: ask, grant it in the Approval panel, then draw. The approval covers the material, the operator, its parameters and the recipe’s path.',
    noMaterial: 'This task is bound to no material.',
    material: 'Material',
    chooseSource: 'Choose a source',
    sourceRoot: 'Source root',
    columns: 'Columns',
    firstRow: 'First row',
    lastRow: 'Last row',
    missingCells: 'Missing cells',
    operator: 'Operator',
    recipe: 'Recipe',
    parameters: 'Operator parameters (JSON, without the selection)',
    asking: 'Asking…',
    askForConsent: 'Ask for consent',
    drawing: 'Drawing…',
    drawTheFigure: 'Draw the figure',
    pendingBefore: 'Approval',
    pendingAfter: 'is pending. Grant it in the Approval panel, then draw.',
    refused: 'The service refused that: ',
    noFigure: '— no figure (the operator’s result is not one)',
    derivation: (path) => `The derivation is recorded in ${path}.`,
    notJson: (error) => `the operator's parameters are not JSON: ${error}`,
    notObject: "the operator's parameters must be one JSON object",
    carriesSelection: 'the parameters must not carry a selection: the fields above state it',
    nameColumn: 'name at least one column',
    rowsWhole: 'the rows must be whole numbers with start at least 1 and end at least start',
    askFirst: 'ask for consent first: a figure runs under an approval',
    recipeReady: (path) => `Recipe ${path} is readable.`,
    recipeMissing: (path) =>
      `Recipe ${path} does not exist. Create the file at the workspace root, or change Recipe to an existing path; a valid example follows.`,
    recipeUnreadable: (path) =>
      `Recipe ${path} cannot be read. Check that it is a readable file in the workspace; a valid example follows.`,
    recipeInvalid: (path, detail) =>
      `Recipe ${path} is not a chart recipe this build can read: ${detail}. Fix it using the example below.`,
    recipeTemplate: 'Valid recipe example',
    approvalStillValid:
      'The approval is still valid: after fixing the recipe or environment, draw again without asking for consent a second time.',
    approvalSpent:
      'That approval was used or is no longer valid; ask for consent again before drawing.',
    approvalChanged:
      'The recipe path or request arguments changed; ask for consent again before drawing.',
  },
  plan: {
    title: 'Plan',
    note: (skill, digest) =>
      `Declared by ${skill} (digest ${digest}). A declaration, not a record: what actually ran is under Steps.`,
  },
  steps: {
    title: 'Steps',
    note: 'What actually ran. Each step belongs to a run and to that run’s attempt.',
    attempt: (attempt) => `attempt ${attempt}`,
    run: (run) => `run ${run}`,
  },
  sources: {
    title: 'Source anchors',
    note: 'The material this task is bound to. A task binds by content hash, not by path: a path moves, a content hash does not.',
    anchorKey: (key) => `anchor key ${key}`,
    path: (path) => `path ${path}`,
    sha256: (hash) => `sha256 ${hash}`,
    bytes: (size) => `${size} bytes`,
    readability: (readability) => `readability ${readability}`,
  },
  records: {
    title: 'Evidence ledger',
    note: 'Every record the ledger holds, and whose words each one is. A report may cite a person’s record and may not cite a model’s proposal: the service keeps the proposal as the record of what was claimed.',
    nothing: 'The ledger holds no records.',
    record: (id) => `record ${id}`,
    writtenBy: (id) => `written by ${id}`,
    status: (status) => `status ${status}`,
    kind: (kind) => `kind ${kind}`,
    text: (text) => `text ${text}`,
  },
  interrupted: {
    title: 'Interrupted publication',
    note: 'What a crash left undone in one revision loop’s publication, and the record cannot say whether it landed. The service answers for one receipt: an interrupted publication belongs to the loop that opened it, and a loop is named by its import receipt.',
    receiptLabel: 'The loop’s import receipt',
    ask: 'Ask about this publication',
    notAsked:
      'No loop receipt is named yet. Name an import receipt and the service will say whether that loop holds an interrupted publication.',
    status: 'Interrupted: the record cannot say whether this publication landed.',
    noInterruption: (receipt) =>
      `No interrupted publication for receipt ${receipt}: the loop is quiet, or the record does not hold that receipt.`,
    serviceSays: 'The service says: ',
    operation: (id) => `operation ${id}`,
    importReceipt: (id) => `import receipt ${id}`,
    copyKey: (key) => `copy ${key}`,
    publicationKey: (key) => `publication ${key}`,
    manifestKey: (key) => `manifest ${key}`,
    publicationArtifact: (id) => `publication artefact ${id}`,
    importArtifact: (id) => `import artefact ${id}`,
    edited: (hash) => `edited bytes sha256 ${hash}`,
  },
}

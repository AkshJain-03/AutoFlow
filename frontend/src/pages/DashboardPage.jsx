import React, { useState, useEffect } from 'react';
import { useAuth } from '../context/AuthContext';
import client from '../api/client';
import {
  Bot, LogOut, Play, Sparkles, Clock, CheckCircle2, History, Plus,
  FileText, HardDrive, AlertCircle, Loader2, Save, Trash2, ArrowRight,
  BarChart3, PieChart, TrendingUp, Zap, LayoutTemplate, Download, XCircle
} from 'lucide-react';
import templates from '../../../shared/templates.json';

const DashboardPage = () => {
  const { user, logout } = useAuth();
  const [prompt, setPrompt] = useState('');
  const [loading, setLoading] = useState(false);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState(null);
  const [parsedResult, setParsedResult] = useState(null);
  const [workflows, setWorkflows] = useState([]);
  const [workflowsLoading, setWorkflowsLoading] = useState(true);

  const samplePrompts = [
    "Backup my React project every Friday and generate a README.",
    "Compress folder /docs, convert notes.md to PDF, and commit to Git.",
    "Organize my Downloads folder and delete temporary .tmp files daily."
  ];

  const fetchWorkflows = async () => {
    try {
      setWorkflowsLoading(true);
      const res = await client.get('/workflows');
      setWorkflows(res.data.items || []);
    } catch (err) {
      console.error('Failed to fetch workflows:', err);
    } finally {
      setWorkflowsLoading(false);
    }
  };

  const [analytics, setAnalytics] = useState(null);
  const [analyticsLoading, setAnalyticsLoading] = useState(true);
  const [activeTab, setActiveTab] = useState('workflows');
  const [savingTemplateId, setSavingTemplateId] = useState(null);

  const fetchAnalytics = async () => {
    try {
      setAnalyticsLoading(true);
      const res = await client.get('/analytics/overview');
      setAnalytics(res.data);
      setTotalExecutions(res.data.executions?.total || 0);
    } catch (err) {
      console.error('Failed to fetch analytics:', err);
    } finally {
      setAnalyticsLoading(false);
    }
  };

  const handleUseTemplate = async (template) => {
    setSavingTemplateId(template.id);
    try {
      const payload = {
        title: template.title,
        description: template.description,
        trigger_type: template.trigger.type,
        trigger_config: template.trigger,
        actions: template.actions.map((act, idx) => ({
          action_type: act.type,
          params: act.params || {},
          order: idx
        }))
      };
      await client.post('/workflows', payload);
      await fetchWorkflows();
      await fetchAnalytics();
    } catch (err) {
      console.error('Failed to save template:', err);
    } finally {
      setSavingTemplateId(null);
    }
  };

  useEffect(() => {
    fetchWorkflows();
    fetchAnalytics();
  }, []);

  const handleGenerateWorkflow = async () => {
    if (!prompt.trim()) return;
    setLoading(true);
    setError(null);
    setParsedResult(null);

    try {
      const res = await client.post('/prompts/parse', { prompt });
      setParsedResult(res.data);
    } catch (err) {
      const msg = err.response?.data?.detail || err.message || 'Failed to parse prompt with AI';
      setError(msg);
    } finally {
      setLoading(false);
    }
  };

  const handleSaveWorkflow = async () => {
    if (!parsedResult || !parsedResult.parsed_workflow) return;
    setSaving(true);
    setError(null);

    try {
      const wf = parsedResult.parsed_workflow;
      const payload = {
        title: wf.title || 'Automated Workflow',
        description: wf.description || prompt,
        trigger_type: wf.trigger?.type || 'manual',
        trigger_config: wf.trigger || {},
        actions: wf.actions?.map((act, idx) => ({
          action_type: act.type,
          params: act.params || {},
          order: idx
        })) || []
      };

      await client.post('/workflows', payload);
      setParsedResult(null);
      setPrompt('');
      await fetchWorkflows();
    } catch (err) {
      const msg = err.response?.data?.detail || err.message || 'Failed to save workflow';
      setError(msg);
    } finally {
      setSaving(false);
    }
  };

  const [executingWfId, setExecutingWfId] = useState(null);
  const [executionToast, setExecutionToast] = useState(null);
  const [totalExecutions, setTotalExecutions] = useState(0);

  const [historyModalOpen, setHistoryModalOpen] = useState(false);
  const [selectedWfForHistory, setSelectedWfForHistory] = useState(null);
  const [historyLogs, setHistoryLogs] = useState([]);
  const [historyLoading, setHistoryLoading] = useState(false);
  const [selectedLogDetail, setSelectedLogDetail] = useState(null);

  const handleViewHistory = async (wf) => {
    setSelectedWfForHistory(wf);
    setHistoryModalOpen(true);
    setHistoryLoading(true);
    setSelectedLogDetail(null);
    try {
      const res = await client.get(`/workflows/${wf.id}/executions`);
      setHistoryLogs(res.data.items || []);
    } catch (err) {
      console.error('Failed to fetch execution history:', err);
      setHistoryLogs([]);
    } finally {
      setHistoryLoading(false);
    }
  };

  const handleExecuteWorkflow = async (id) => {
    setExecutingWfId(id);
    setExecutionToast(null);

    try {
      const res = await client.post(`/workflows/${id}/execute`);
      const exec = res.data;
      setTotalExecutions(prev => prev + 1);

      if (exec.status === 'success') {
        setExecutionToast({ type: 'success', message: `Workflow executed successfully! Log: ${exec.log.slice(0, 100)}...` });
      } else {
        setExecutionToast({ type: 'error', message: `Workflow execution failed: ${exec.error_message}` });
      }
    } catch (err) {
      const msg = err.response?.data?.detail || err.message || 'Execution failed';
      setExecutionToast({ type: 'error', message: msg });
    } finally {
      setExecutingWfId(null);
    }
  };

  const handleDeleteWorkflow = async (id) => {
    try {
      await client.delete(`/workflows/${id}`);
      await fetchWorkflows();
    } catch (err) {
      console.error('Failed to delete workflow:', err);
    }
  };

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 flex flex-col">
      {/* Top Navbar */}
      <header className="border-b border-slate-800 bg-slate-900/50 backdrop-blur-md sticky top-0 z-50 px-6 py-4 flex justify-between items-center">
        <div className="flex items-center space-x-3">
          <div className="p-2 bg-blue-600/20 text-blue-500 rounded-lg border border-blue-500/30">
            <Bot className="w-6 h-6" />
          </div>
          <div>
            <h1 className="font-bold text-lg leading-none">AutoFlow</h1>
            <span className="text-xs text-slate-400">Prompt-Driven Automation</span>
          </div>
        </div>

        <div className="flex items-center space-x-4">
          <span className="text-xs text-slate-400 bg-slate-800/60 px-3 py-1.5 rounded-lg border border-slate-700/50">
            {user?.email}
          </span>
          <button
            onClick={logout}
            className="text-xs flex items-center space-x-1.5 bg-slate-800 hover:bg-slate-700 text-slate-300 px-3 py-1.5 rounded-lg transition-colors"
          >
            <LogOut className="w-3.5 h-3.5" />
            <span>Sign Out</span>
          </button>
        </div>
      </header>

      {/* Main Dashboard Content */}
      <main className="flex-1 max-w-7xl w-full mx-auto p-6 space-y-8">
        {/* Hero Prompt Bar */}
        <section className="bg-slate-900 border border-slate-800 rounded-2xl p-6 shadow-xl relative overflow-hidden">
          <div className="absolute top-0 right-0 p-8 opacity-10 pointer-events-none">
            <Sparkles className="w-48 h-48 text-blue-500" />
          </div>

          <h2 className="text-xl font-semibold text-white mb-2 flex items-center space-x-2">
            <Sparkles className="w-5 h-5 text-blue-400" />
            <span>What workflow would you like to automate?</span>
          </h2>
          <p className="text-sm text-slate-400 mb-4">Describe your task in natural language. AutoFlow will parse it into a structured workflow.</p>

          <div className="space-y-3">
            <textarea
              rows={3}
              value={prompt}
              onChange={(e) => setPrompt(e.target.value)}
              placeholder="e.g. Backup my React project every Friday, generate a README, and push to GitHub..."
              className="w-full bg-slate-950 border border-slate-800 rounded-xl p-4 text-slate-100 placeholder-slate-600 focus:outline-none focus:border-blue-500 transition-all resize-none text-sm"
            />
            <div className="flex justify-between items-center flex-wrap gap-3">
              <div className="flex flex-wrap gap-2">
                {samplePrompts.map((sample, idx) => (
                  <button
                    key={idx}
                    onClick={() => setPrompt(sample)}
                    className="text-xs bg-slate-800/80 hover:bg-slate-800 text-slate-400 hover:text-slate-200 px-3 py-1.5 rounded-lg border border-slate-700/40 transition-colors"
                  >
                    "{sample.slice(0, 35)}..."
                  </button>
                ))}
              </div>
              <button
                onClick={handleGenerateWorkflow}
                disabled={!prompt.trim() || loading}
                className="bg-blue-600 hover:bg-blue-500 disabled:opacity-50 text-white text-sm font-medium px-5 py-2.5 rounded-xl flex items-center space-x-2 transition-all shadow-lg shadow-blue-900/30"
              >
                {loading ? (
                  <>
                    <Loader2 className="w-4 h-4 animate-spin" />
                    <span>Parsing Prompt...</span>
                  </>
                ) : (
                  <>
                    <Play className="w-4 h-4" />
                    <span>Generate Workflow</span>
                  </>
                )}
              </button>
            </div>
          </div>

          {/* Error Alert */}
          {error && (
            <div className="mt-4 bg-red-950/50 border border-red-800 text-red-300 p-4 rounded-xl text-xs flex items-start space-x-2">
              <AlertCircle className="w-4 h-4 text-red-400 shrink-0 mt-0.5" />
              <span>{error}</span>
            </div>
          )}

          {/* AI Workflow Preview Card */}
          {parsedResult && parsedResult.parsed_workflow && (
            <div className="mt-6 bg-slate-950 border border-blue-500/30 rounded-xl p-5 space-y-4">
              <div className="flex justify-between items-center border-b border-slate-800 pb-3">
                <div>
                  <span className="text-xs uppercase font-semibold text-blue-400 tracking-wider">AI Generated Workflow</span>
                  <h3 className="text-lg font-bold text-white">{parsedResult.parsed_workflow.title}</h3>
                  {parsedResult.parsed_workflow.description && (
                    <p className="text-xs text-slate-400">{parsedResult.parsed_workflow.description}</p>
                  )}
                </div>
                <button
                  onClick={handleSaveWorkflow}
                  disabled={saving}
                  className="bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-medium px-4 py-2 rounded-lg flex items-center space-x-1.5 transition-all shadow-md shadow-emerald-900/20"
                >
                  {saving ? (
                    <>
                      <Loader2 className="w-3.5 h-3.5 animate-spin" />
                      <span>Saving...</span>
                    </>
                  ) : (
                    <>
                      <Save className="w-3.5 h-3.5" />
                      <span>Save Workflow</span>
                    </>
                  )}
                </button>
              </div>

              {/* Trigger Info */}
              <div className="flex items-center space-x-2 text-xs text-amber-400 bg-amber-950/30 border border-amber-800/40 p-2.5 rounded-lg">
                <Clock className="w-4 h-4 shrink-0" />
                <span>
                  <strong>Trigger:</strong> {parsedResult.parsed_workflow.trigger?.type || 'manual'}
                  {parsedResult.parsed_workflow.trigger?.time && ` at ${parsedResult.parsed_workflow.trigger.time}`}
                </span>
              </div>

              {/* Action Steps */}
              <div>
                <h4 className="text-xs font-medium text-slate-400 uppercase tracking-wider mb-2">Action Steps:</h4>
                <div className="space-y-2">
                  {parsedResult.parsed_workflow.actions?.map((act, idx) => (
                    <div key={idx} className="bg-slate-900 border border-slate-800 p-3 rounded-lg flex items-center justify-between text-xs">
                      <div className="flex items-center space-x-3">
                        <span className="w-5 h-5 rounded-full bg-blue-600/20 text-blue-400 border border-blue-500/30 flex items-center justify-center font-bold text-[10px]">
                          {idx + 1}
                        </span>
                        <span className="font-semibold text-slate-200">{act.type}</span>
                      </div>
                      <code className="text-[11px] text-slate-400 bg-slate-950 px-2 py-1 rounded border border-slate-800">
                        {JSON.stringify(act.params)}
                      </code>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          )}
        </section>

        {/* Stats Grid */}
        <section className="grid grid-cols-1 md:grid-cols-4 gap-4">
          <div className="bg-slate-900 border border-slate-800 p-5 rounded-xl">
            <div className="flex justify-between items-start text-slate-400 mb-2">
              <span className="text-xs font-medium uppercase tracking-wider">Active Workflows</span>
              <Bot className="w-4 h-4 text-blue-400" />
            </div>
            <div className="text-2xl font-bold text-white">{analytics?.workflows?.active ?? workflows.length}</div>
            <span className="text-xs text-slate-500">{analytics?.workflows?.inactive ?? 0} inactive</span>
          </div>

          <div className="bg-slate-900 border border-slate-800 p-5 rounded-xl">
            <div className="flex justify-between items-start text-slate-400 mb-2">
              <span className="text-xs font-medium uppercase tracking-wider">Executions</span>
              <History className="w-4 h-4 text-emerald-400" />
            </div>
            <div className="text-2xl font-bold text-white">{totalExecutions}</div>
            <span className="text-xs text-slate-500">{analytics?.executions?.success_rate ?? 0}% success rate</span>
          </div>

          <div className="bg-slate-900 border border-slate-800 p-5 rounded-xl">
            <div className="flex justify-between items-start text-slate-400 mb-2">
              <span className="text-xs font-medium uppercase tracking-wider">Schedules</span>
              <Clock className="w-4 h-4 text-amber-400" />
            </div>
            <div className="text-2xl font-bold text-white">
              {workflows.filter(w => w.trigger_type !== 'manual').length}
            </div>
            <span className="text-xs text-slate-500">Scheduled active jobs</span>
          </div>

          <div className="bg-slate-900 border border-slate-800 p-5 rounded-xl">
            <div className="flex justify-between items-start text-slate-400 mb-2">
              <span className="text-xs font-medium uppercase tracking-wider">AI Prompts</span>
              <Sparkles className="w-4 h-4 text-purple-400" />
            </div>
            <div className="text-2xl font-bold text-white">{analytics?.prompts?.total_parsed ?? 0}</div>
            <span className="text-xs text-emerald-400 flex items-center space-x-1 mt-1">
              <CheckCircle2 className="w-3 h-3" />
              <span>{analytics?.prompts?.parse_success_rate ?? 0}% parse rate</span>
            </span>
          </div>
        </section>

        {/* Tab Navigation */}
        <div className="flex space-x-1 bg-slate-900 border border-slate-800 rounded-xl p-1">
          {[
            { id: 'workflows', label: 'Workflows', icon: Bot },
            { id: 'analytics', label: 'Analytics', icon: BarChart3 },
            { id: 'templates', label: 'Templates', icon: LayoutTemplate }
          ].map(tab => (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              className={`flex-1 flex items-center justify-center space-x-2 py-2.5 rounded-lg text-xs font-semibold transition-all ${
                activeTab === tab.id
                  ? 'bg-blue-600 text-white shadow-lg shadow-blue-600/20'
                  : 'text-slate-400 hover:text-white hover:bg-slate-800'
              }`}
            >
              <tab.icon className="w-4 h-4" />
              <span>{tab.label}</span>
            </button>
          ))}
        </div>

        {/* Analytics Tab */}
        {activeTab === 'analytics' && (
          <section className="space-y-4">
            {analyticsLoading ? (
              <div className="py-12 text-center text-slate-500 flex justify-center items-center space-x-2">
                <Loader2 className="w-5 h-5 animate-spin" />
                <span className="text-xs">Loading analytics...</span>
              </div>
            ) : analytics ? (
              <>
                {/* Analytics Row 1 */}
                <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                  {/* Success Rate Ring */}
                  <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6 flex flex-col items-center justify-center">
                    <span className="text-[10px] uppercase font-bold tracking-wider text-slate-400 mb-4">Execution Success Rate</span>
                    <div className="relative w-32 h-32">
                      <svg className="w-full h-full -rotate-90" viewBox="0 0 100 100">
                        <circle cx="50" cy="50" r="42" fill="none" stroke="#1e293b" strokeWidth="8" />
                        <circle cx="50" cy="50" r="42" fill="none"
                          stroke={analytics.executions.success_rate >= 80 ? '#10b981' : analytics.executions.success_rate >= 50 ? '#f59e0b' : '#ef4444'}
                          strokeWidth="8" strokeLinecap="round"
                          strokeDasharray={`${analytics.executions.success_rate * 2.64} ${264 - analytics.executions.success_rate * 2.64}`}
                          className="transition-all duration-1000 ease-out"
                        />
                      </svg>
                      <div className="absolute inset-0 flex flex-col items-center justify-center">
                        <span className="text-3xl font-bold text-white">{analytics.executions.success_rate}%</span>
                        <span className="text-[10px] text-slate-400">success</span>
                      </div>
                    </div>
                    <div className="flex items-center space-x-4 mt-4 text-xs">
                      <span className="flex items-center space-x-1"><span className="w-2 h-2 rounded-full bg-emerald-500"></span><span className="text-slate-400">{analytics.executions.by_status?.success ?? 0} passed</span></span>
                      <span className="flex items-center space-x-1"><span className="w-2 h-2 rounded-full bg-red-500"></span><span className="text-slate-400">{analytics.executions.by_status?.failed ?? 0} failed</span></span>
                    </div>
                  </div>

                  {/* Trigger Breakdown */}
                  <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6">
                    <span className="text-[10px] uppercase font-bold tracking-wider text-slate-400">Trigger Breakdown</span>
                    <div className="mt-4 space-y-3">
                      {Object.entries(analytics.workflows.trigger_breakdown || {}).map(([type, count]) => {
                        const total = analytics.workflows.total || 1;
                        const pct = Math.round((count / total) * 100);
                        const colors = {
                          manual: 'bg-slate-500', daily: 'bg-blue-500', weekly: 'bg-emerald-500',
                          monthly: 'bg-amber-500', specific_date: 'bg-purple-500', on_startup: 'bg-pink-500'
                        };
                        return (
                          <div key={type}>
                            <div className="flex justify-between text-xs mb-1">
                              <span className="text-slate-300 capitalize">{type.replace('_', ' ')}</span>
                              <span className="text-slate-400">{count} ({pct}%)</span>
                            </div>
                            <div className="w-full bg-slate-800 rounded-full h-2">
                              <div className={`${colors[type] || 'bg-blue-500'} h-2 rounded-full transition-all duration-700`} style={{ width: `${pct}%` }} />
                            </div>
                          </div>
                        );
                      })}
                      {Object.keys(analytics.workflows.trigger_breakdown || {}).length === 0 && (
                        <p className="text-xs text-slate-500 py-4 text-center">No workflows created yet.</p>
                      )}
                    </div>
                  </div>

                  {/* Top Actions */}
                  <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6">
                    <span className="text-[10px] uppercase font-bold tracking-wider text-slate-400">Top Actions Used</span>
                    <div className="mt-4 space-y-2">
                      {Object.entries(analytics.top_actions || {}).slice(0, 6).map(([action, count], idx) => (
                        <div key={action} className="flex items-center justify-between bg-slate-950 border border-slate-800 rounded-lg px-3 py-2">
                          <div className="flex items-center space-x-2">
                            <span className="w-5 h-5 rounded-full bg-blue-600/20 text-blue-400 border border-blue-500/30 flex items-center justify-center font-bold text-[9px]">{idx + 1}</span>
                            <span className="text-xs text-slate-200 font-medium">{action.replace(/_/g, ' ')}</span>
                          </div>
                          <span className="text-[11px] text-slate-400 font-semibold">{count}×</span>
                        </div>
                      ))}
                      {Object.keys(analytics.top_actions || {}).length === 0 && (
                        <p className="text-xs text-slate-500 py-4 text-center">No actions recorded yet.</p>
                      )}
                    </div>
                  </div>
                </div>

                {/* Recent Executions Timeline */}
                <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6">
                  <span className="text-[10px] uppercase font-bold tracking-wider text-slate-400">Recent Executions</span>
                  <div className="mt-4 space-y-2">
                    {(analytics.executions.recent || []).length === 0 ? (
                      <p className="text-xs text-slate-500 py-4 text-center">No executions yet.</p>
                    ) : (
                      analytics.executions.recent.map((exec) => (
                        <div key={exec.id} className="flex items-center justify-between bg-slate-950 border border-slate-800 rounded-lg px-4 py-3">
                          <div className="flex items-center space-x-3">
                            {exec.status === 'success'
                              ? <CheckCircle2 className="w-4 h-4 text-emerald-400 shrink-0" />
                              : <XCircle className="w-4 h-4 text-red-400 shrink-0" />}
                            <div>
                              <span className="text-xs text-slate-200 font-medium">Workflow #{exec.workflow_id}</span>
                              <span className="text-[11px] text-slate-500 ml-2">
                                {exec.created_at ? new Date(exec.created_at).toLocaleString() : 'N/A'}
                              </span>
                            </div>
                          </div>
                          <div className="flex items-center space-x-3">
                            {exec.duration_seconds !== null && (
                              <span className="text-[11px] text-slate-400">{exec.duration_seconds}s</span>
                            )}
                            <span className={`px-2 py-0.5 rounded text-[10px] uppercase font-bold border ${
                              exec.status === 'success' ? 'bg-emerald-950 text-emerald-400 border-emerald-800' : 'bg-red-950 text-red-400 border-red-800'
                            }`}>{exec.status}</span>
                          </div>
                        </div>
                      ))
                    )}
                  </div>
                </div>
              </>
            ) : (
              <p className="text-xs text-slate-500 text-center py-8">Analytics data unavailable.</p>
            )}
          </section>
        )}

        {/* Templates Tab */}
        {activeTab === 'templates' && (
          <section className="bg-slate-900 border border-slate-800 rounded-2xl p-6">
            <div className="flex justify-between items-center mb-6">
              <div>
                <h3 className="font-semibold text-lg text-white">Workflow Template Gallery</h3>
                <p className="text-xs text-slate-400 mt-1">Pre-built automation templates. Click "Use" to instantly add one to your workflows.</p>
              </div>
              <LayoutTemplate className="w-5 h-5 text-purple-400" />
            </div>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {(templates.templates || []).map((tpl) => (
                <div key={tpl.id} className="bg-slate-950 border border-slate-800 hover:border-slate-700 rounded-xl p-5 transition-all group">
                  <div className="flex justify-between items-start mb-3">
                    <div>
                      <h4 className="text-sm font-semibold text-white group-hover:text-blue-300 transition-colors">{tpl.title}</h4>
                      <p className="text-xs text-slate-400 mt-1">{tpl.description}</p>
                    </div>
                    <span className="text-[10px] uppercase font-bold px-2 py-0.5 rounded bg-purple-950 text-purple-400 border border-purple-800/40 shrink-0 ml-2">
                      {tpl.trigger.type.replace('_', ' ')}
                    </span>
                  </div>
                  <div className="flex flex-wrap gap-1.5 mb-4">
                    {tpl.actions.map((act, idx) => (
                      <span key={idx} className="text-[10px] px-2 py-0.5 rounded bg-slate-900 border border-slate-800 text-slate-300">
                        {act.type.replace(/_/g, ' ')}
                      </span>
                    ))}
                  </div>
                  <button
                    onClick={() => handleUseTemplate(tpl)}
                    disabled={savingTemplateId === tpl.id}
                    className="w-full bg-blue-600/20 hover:bg-blue-600/30 text-blue-400 hover:text-blue-300 border border-blue-500/30 text-xs py-2 rounded-lg flex items-center justify-center space-x-2 transition-colors"
                  >
                    {savingTemplateId === tpl.id ? (
                      <><Loader2 className="w-3.5 h-3.5 animate-spin" /><span>Adding...</span></>
                    ) : (
                      <><Download className="w-3.5 h-3.5" /><span>Use This Template</span></>
                    )}
                  </button>
                </div>
              ))}
            </div>
          </section>
        )}

        {/* Workflows List */}
        {activeTab === 'workflows' && (
        <section className="bg-slate-900 border border-slate-800 rounded-2xl p-6">
          <div className="flex justify-between items-center mb-6">
            <h3 className="font-semibold text-lg text-white">Your Workflows</h3>
          </div>

          {executionToast && (
            <div className={`mb-4 p-3 rounded-xl text-xs flex items-center justify-between border ${
              executionToast.type === 'success'
                ? 'bg-emerald-950/40 border-emerald-800/60 text-emerald-300'
                : 'bg-red-950/40 border-red-800/60 text-red-300'
            }`}>
              <div className="flex items-center space-x-2">
                {executionToast.type === 'success' ? <CheckCircle2 className="w-4 h-4 text-emerald-400 shrink-0" /> : <AlertCircle className="w-4 h-4 text-red-400 shrink-0" />}
                <span>{executionToast.message}</span>
              </div>
              <button onClick={() => setExecutionToast(null)} className="text-slate-400 hover:text-white font-bold ml-2">✕</button>
            </div>
          )}

          {workflowsLoading ? (
            <div className="py-12 text-center text-slate-500 flex justify-center items-center space-x-2">
              <Loader2 className="w-5 h-5 animate-spin" />
              <span className="text-xs">Loading workflows...</span>
            </div>
          ) : workflows.length === 0 ? (
            <div className="text-center py-12 border-2 border-dashed border-slate-800 rounded-xl">
              <Bot className="w-12 h-12 text-slate-700 mx-auto mb-3" />
              <h4 className="text-slate-300 font-medium mb-1">No workflows created yet</h4>
              <p className="text-xs text-slate-500 max-w-sm mx-auto mb-4">Type a prompt in the box above to generate your first automated workflow using open-source AI.</p>
            </div>
          ) : (
            <div className="grid grid-cols-1 gap-4">
              {workflows.map((wf) => (
                <div key={wf.id} className="bg-slate-950 border border-slate-800 hover:border-slate-700 p-4 rounded-xl flex items-center justify-between transition-all">
                  <div className="space-y-1">
                    <div className="flex items-center space-x-3">
                      <h4 className="font-semibold text-slate-100 text-sm">{wf.title}</h4>
                      <span className="text-[10px] uppercase font-bold px-2 py-0.5 rounded bg-blue-950 text-blue-400 border border-blue-800/40">
                        {wf.trigger_type}
                      </span>
                    </div>
                    {wf.description && <p className="text-xs text-slate-400">{wf.description}</p>}
                    <div className="flex items-center space-x-2 text-[11px] text-slate-500 pt-1">
                      <span>{wf.actions?.length || 0} action steps</span>
                      <span>•</span>
                      <span>Created {new Date(wf.created_at).toLocaleDateString()}</span>
                    </div>
                  </div>

                  <div className="flex items-center space-x-2">
                    <button
                      onClick={() => handleViewHistory(wf)}
                      className="bg-slate-900 hover:bg-slate-800 text-slate-300 border border-slate-800 text-xs px-3 py-1.5 rounded-lg flex items-center space-x-1.5 transition-colors"
                      title="View Execution History"
                    >
                      <History className="w-3.5 h-3.5 text-emerald-400" />
                      <span>History</span>
                    </button>

                    <button
                      onClick={() => handleExecuteWorkflow(wf.id)}
                      disabled={executingWfId === wf.id}
                      className="bg-blue-600/20 hover:bg-blue-600/30 text-blue-400 hover:text-blue-300 border border-blue-500/30 text-xs px-3 py-1.5 rounded-lg flex items-center space-x-1.5 transition-colors"
                      title="Run Workflow"
                    >
                      {executingWfId === wf.id ? (
                        <>
                          <Loader2 className="w-3.5 h-3.5 animate-spin" />
                          <span>Running...</span>
                        </>
                      ) : (
                        <>
                          <Play className="w-3.5 h-3.5" />
                          <span>Run</span>
                        </>
                      )}
                    </button>

                    <button
                      onClick={() => handleDeleteWorkflow(wf.id)}
                      className="p-2 text-slate-500 hover:text-red-400 hover:bg-slate-900 rounded-lg transition-colors"
                      title="Delete Workflow"
                    >
                      <Trash2 className="w-4 h-4" />
                    </button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </section>
        )}
      </main>

      {/* Execution History Modal */}
      {historyModalOpen && (
        <div className="fixed inset-0 z-50 bg-black/70 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="bg-slate-900 border border-slate-800 rounded-2xl w-full max-w-3xl max-h-[85vh] flex flex-col shadow-2xl overflow-hidden">
            {/* Modal Header */}
            <div className="p-5 border-b border-slate-800 flex justify-between items-center bg-slate-950">
              <div>
                <span className="text-[10px] uppercase font-bold tracking-wider text-emerald-400">Execution History Log</span>
                <h3 className="text-lg font-bold text-white">{selectedWfForHistory?.title}</h3>
              </div>
              <button
                onClick={() => setHistoryModalOpen(false)}
                className="text-slate-400 hover:text-white p-1 rounded-lg hover:bg-slate-800 transition-colors"
              >
                ✕
              </button>
            </div>

            {/* Modal Content */}
            <div className="p-6 overflow-y-auto space-y-4 flex-1">
              {historyLoading ? (
                <div className="py-12 text-center text-slate-500 flex justify-center items-center space-x-2">
                  <Loader2 className="w-5 h-5 animate-spin" />
                  <span className="text-xs">Loading execution logs...</span>
                </div>
              ) : historyLogs.length === 0 ? (
                <div className="text-center py-12 border-2 border-dashed border-slate-800 rounded-xl">
                  <History className="w-10 h-10 text-slate-700 mx-auto mb-2" />
                  <p className="text-xs text-slate-400">No execution runs recorded yet for this workflow.</p>
                </div>
              ) : (
                <div className="space-y-3">
                  {historyLogs.map((log) => (
                    <div
                      key={log.id}
                      className="bg-slate-950 border border-slate-800 rounded-xl p-4 cursor-pointer hover:border-slate-700 transition-all"
                      onClick={() => setSelectedLogDetail(selectedLogDetail?.id === log.id ? null : log)}
                    >
                      <div className="flex justify-between items-center">
                        <div className="flex items-center space-x-3">
                          <span className={`px-2 py-0.5 rounded text-[10px] uppercase font-bold border ${
                            log.status === 'success'
                              ? 'bg-emerald-950 text-emerald-400 border-emerald-800'
                              : 'bg-red-950 text-red-400 border-red-800'
                          }`}>
                            {log.status}
                          </span>
                          <span className="text-xs text-slate-300 font-medium">
                            Run #{log.id} • {new Date(log.created_at).toLocaleString()}
                          </span>
                        </div>
                        <span className="text-xs text-blue-400 font-semibold">
                          {selectedLogDetail?.id === log.id ? 'Hide Log ▲' : 'View Log ▼'}
                        </span>
                      </div>

                      {/* Expanded Terminal Log */}
                      {selectedLogDetail?.id === log.id && (
                        <div className="mt-3 bg-black border border-slate-800 rounded-lg p-3 font-mono text-[11px] text-emerald-400 overflow-x-auto whitespace-pre-wrap">
                          {log.log || log.error_message || 'No log output captured.'}
                        </div>
                      )}
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default DashboardPage;

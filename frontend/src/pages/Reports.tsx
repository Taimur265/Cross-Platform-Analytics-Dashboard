import { useState, useEffect } from 'react'
import { reportsApi } from '../services/api'
import { Plus, Download, Trash2, FileText, Loader } from 'lucide-react'

export default function Reports() {
  const [loading, setLoading] = useState(true)
  const [reports, setReports] = useState<any[]>([])
  const [showCreateModal, setShowCreateModal] = useState(false)
  const [creating, setCreating] = useState(false)
  const [newReport, setNewReport] = useState({
    report_type: 'comprehensive',
    title: '',
    description: '',
    start_date: new Date(Date.now() - 30 * 24 * 60 * 60 * 1000).toISOString().split('T')[0],
    end_date: new Date().toISOString().split('T')[0],
  })

  useEffect(() => {
    fetchReports()
  }, [])

  const fetchReports = async () => {
    try {
      const res = await reportsApi.getAll()
      setReports(res.data)
    } catch (err) {
      console.error('Failed to fetch reports', err)
    } finally {
      setLoading(false)
    }
  }

  const handleCreateReport = async (e: React.FormEvent) => {
    e.preventDefault()
    setCreating(true)
    try {
      await reportsApi.create({
        ...newReport,
        start_date: new Date(newReport.start_date).toISOString(),
        end_date: new Date(newReport.end_date).toISOString(),
      })
      setShowCreateModal(false)
      setNewReport({
        report_type: 'comprehensive',
        title: '',
        description: '',
        start_date: new Date(Date.now() - 30 * 24 * 60 * 60 * 1000).toISOString().split('T')[0],
        end_date: new Date().toISOString().split('T')[0],
      })
      fetchReports()
    } catch (err) {
      console.error('Failed to create report', err)
    } finally {
      setCreating(false)
    }
  }

  const handleDownload = async (reportId: number, format: 'pdf' | 'excel') => {
    try {
      const response = format === 'pdf'
        ? await reportsApi.downloadPdf(reportId)
        : await reportsApi.downloadExcel(reportId)

      const url = window.URL.createObjectURL(new Blob([response.data]))
      const link = document.createElement('a')
      link.href = url
      link.setAttribute('download', `report.${format === 'pdf' ? 'pdf' : 'xlsx'}`)
      document.body.appendChild(link)
      link.click()
      link.remove()
    } catch (err) {
      console.error('Failed to download report', err)
    }
  }

  const handleDelete = async (id: number) => {
    if (!confirm('Are you sure you want to delete this report?')) return
    try {
      await reportsApi.delete(id)
      fetchReports()
    } catch (err) {
      console.error('Failed to delete report', err)
    }
  }

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-primary-600"></div>
      </div>
    )
  }

  return (
    <div className="space-y-6">
      <div className="flex justify-between items-center">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Reports</h1>
          <p className="text-gray-500">Generate and export analytics reports</p>
        </div>
        <button onClick={() => setShowCreateModal(true)} className="btn-primary flex items-center">
          <Plus className="w-4 h-4 mr-2" />
          Create Report
        </button>
      </div>

      {/* Reports List */}
      <div className="card">
        {reports.length === 0 ? (
          <div className="text-center py-12 text-gray-500">
            <FileText className="w-12 h-12 mx-auto mb-3 text-gray-300" />
            <p>No reports generated yet.</p>
            <p className="text-sm">Create your first report to analyze your performance.</p>
          </div>
        ) : (
          <div className="space-y-4">
            {reports.map((report) => (
              <div key={report.id} className="border border-gray-200 rounded-lg p-4">
                <div className="flex items-start justify-between">
                  <div>
                    <h4 className="font-medium">{report.title}</h4>
                    <p className="text-sm text-gray-500 mt-1">
                      {new Date(report.start_date).toLocaleDateString()} - {new Date(report.end_date).toLocaleDateString()}
                    </p>
                    {report.description && (
                      <p className="text-sm text-gray-600 mt-2">{report.description}</p>
                    )}
                  </div>
                  <div className="flex items-center space-x-2">
                    {report.is_generated ? (
                      <>
                        <button
                          onClick={() => handleDownload(report.id, 'pdf')}
                          className="btn-secondary text-sm py-1 px-3 flex items-center"
                        >
                          <Download className="w-3 h-3 mr-1" />
                          PDF
                        </button>
                        <button
                          onClick={() => handleDownload(report.id, 'excel')}
                          className="btn-secondary text-sm py-1 px-3 flex items-center"
                        >
                          <Download className="w-3 h-3 mr-1" />
                          Excel
                        </button>
                      </>
                    ) : (
                      <span className="flex items-center text-sm text-gray-500">
                        <Loader className="w-4 h-4 mr-1 animate-spin" />
                        Generating...
                      </span>
                    )}
                    <button
                      onClick={() => handleDelete(report.id)}
                      className="text-gray-400 hover:text-red-500 p-1"
                    >
                      <Trash2 className="w-4 h-4" />
                    </button>
                  </div>
                </div>
                <div className="mt-3 flex items-center space-x-4 text-xs text-gray-500">
                  <span className="capitalize">{report.report_type} Report</span>
                  <span>Created {new Date(report.created_at).toLocaleDateString()}</span>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Create Modal */}
      {showCreateModal && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
          <div className="bg-white rounded-lg p-6 w-full max-w-md">
            <h3 className="text-lg font-semibold mb-4">Create Report</h3>
            <form onSubmit={handleCreateReport} className="space-y-4">
              <div>
                <label className="label">Report Type</label>
                <select
                  value={newReport.report_type}
                  onChange={(e) => setNewReport({ ...newReport, report_type: e.target.value })}
                  className="input"
                >
                  <option value="comprehensive">Comprehensive</option>
                  <option value="performance">Performance</option>
                  <option value="audience">Audience</option>
                  <option value="content">Content</option>
                  <option value="competitor">Competitor</option>
                </select>
              </div>
              <div>
                <label className="label">Title</label>
                <input
                  type="text"
                  value={newReport.title}
                  onChange={(e) => setNewReport({ ...newReport, title: e.target.value })}
                  className="input"
                  placeholder="Monthly Performance Report"
                  required
                />
              </div>
              <div>
                <label className="label">Description (optional)</label>
                <textarea
                  value={newReport.description}
                  onChange={(e) => setNewReport({ ...newReport, description: e.target.value })}
                  className="input"
                  rows={3}
                />
              </div>
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="label">Start Date</label>
                  <input
                    type="date"
                    value={newReport.start_date}
                    onChange={(e) => setNewReport({ ...newReport, start_date: e.target.value })}
                    className="input"
                    required
                  />
                </div>
                <div>
                  <label className="label">End Date</label>
                  <input
                    type="date"
                    value={newReport.end_date}
                    onChange={(e) => setNewReport({ ...newReport, end_date: e.target.value })}
                    className="input"
                    required
                  />
                </div>
              </div>
              <div className="flex justify-end space-x-3">
                <button type="button" onClick={() => setShowCreateModal(false)} className="btn-secondary">
                  Cancel
                </button>
                <button type="submit" disabled={creating} className="btn-primary">
                  {creating ? 'Creating...' : 'Create Report'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  )
}

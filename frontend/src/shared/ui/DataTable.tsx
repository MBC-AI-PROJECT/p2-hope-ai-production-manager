import type { Key, ReactNode } from 'react'
import StatePanel from './StatePanel'

export type DataTableColumn<Row> = {
  key: string
  header: string
  render: (row: Row) => ReactNode
}

type DataTableProps<Row> = {
  caption: string
  columns: readonly DataTableColumn<Row>[]
  rows: readonly Row[]
  getRowKey: (row: Row) => Key
  loading?: boolean
  emptyMessage?: string
}

function DataTable<Row>({
  caption,
  columns,
  rows,
  getRowKey,
  loading = false,
  emptyMessage = '표시할 데이터가 없습니다.',
}: DataTableProps<Row>) {
  return (
    <div className="overflow-hidden rounded-card border border-slate-200">
      <div className="overflow-x-auto">
        <table className="min-w-full divide-y divide-slate-200 text-left text-sm">
          <caption className="sr-only">{caption}</caption>
          <thead className="bg-background text-muted-text">
            <tr>
              {columns.map((column) => (
                <th
                  key={column.key}
                  scope="col"
                  className="whitespace-nowrap px-4 py-3 font-semibold"
                >
                  {column.header}
                </th>
              ))}
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-200 bg-surface text-text">
            {loading ? (
              <tr>
                <td colSpan={columns.length} className="p-3">
                  <StatePanel state="loading" />
                </td>
              </tr>
            ) : rows.length === 0 ? (
              <tr>
                <td
                  colSpan={columns.length}
                  className="px-4 py-6 text-center text-muted-text"
                >
                  {emptyMessage}
                </td>
              </tr>
            ) : (
              rows.map((row) => (
                <tr key={getRowKey(row)}>
                  {columns.map((column) => (
                    <td key={column.key} className="px-4 py-3">
                      {column.render(row)}
                    </td>
                  ))}
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </div>
  )
}

export default DataTable

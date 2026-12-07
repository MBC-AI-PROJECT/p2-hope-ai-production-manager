import { useEffect, useId, useRef } from 'react'
import Button from './Button'

type ConfirmDialogProps = {
  open: boolean
  title: string
  description: string
  confirmLabel?: string
  cancelLabel?: string
  onConfirm: () => void
  onCancel: () => void
}

function ConfirmDialog({
  open,
  title,
  description,
  confirmLabel = '확인',
  cancelLabel = '취소',
  onConfirm,
  onCancel,
}: ConfirmDialogProps) {
  const dialogRef = useRef<HTMLDialogElement>(null)
  const cancelButtonRef = useRef<HTMLButtonElement>(null)
  const returnFocusRef = useRef<HTMLElement | null>(null)
  const id = useId()
  const titleId = `confirm-dialog-${id}-title`
  const descriptionId = `confirm-dialog-${id}-description`

  useEffect(() => {
    const dialog = dialogRef.current
    if (!dialog) return

    if (open && !dialog.open) {
      returnFocusRef.current =
        document.activeElement instanceof HTMLElement
          ? document.activeElement
          : null
      dialog.showModal()
      cancelButtonRef.current?.focus()
    } else if (!open && dialog.open) {
      dialog.close()
      returnFocusRef.current?.focus()
      returnFocusRef.current = null
    }
  }, [open])

  return (
    <dialog
      ref={dialogRef}
      aria-labelledby={titleId}
      aria-describedby={descriptionId}
      onKeyDown={(event) => {
        if (event.key === 'Escape') {
          event.preventDefault()
          onCancel()
        }
      }}
      onCancel={(event) => {
        event.preventDefault()
        onCancel()
      }}
      className="fixed inset-0 m-auto max-h-[calc(100%-2rem)] w-[calc(100%-2rem)] max-w-lg rounded-modal border border-slate-200 bg-surface p-0 text-text shadow-xl backdrop:bg-slate-950/60"
    >
      <div className="p-6">
        <h2 id={titleId} className="text-lg font-semibold text-navigation">
          {title}
        </h2>
        <p id={descriptionId} className="mt-3 leading-6 text-muted-text">
          {description}
        </p>
      </div>
      <div className="flex justify-end gap-3 border-t border-slate-200 bg-background p-4">
        <Button
          ref={cancelButtonRef}
          className="!bg-slate-200 !text-text hover:!bg-slate-300"
          onClick={onCancel}
        >
          {cancelLabel}
        </Button>
        <Button onClick={onConfirm}>{confirmLabel}</Button>
      </div>
    </dialog>
  )
}

export default ConfirmDialog

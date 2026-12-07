import type { InputHTMLAttributes } from 'react'

type FormFieldProps = Omit<InputHTMLAttributes<HTMLInputElement>, 'id'> & {
  id: string
  label: string
  helperText?: string
  errorMessage?: string
}

function FormField({
  id,
  label,
  required = false,
  helperText,
  errorMessage,
  className = '',
  ...inputProps
}: FormFieldProps) {
  const descriptionIds = [
    helperText ? `${id}-helper` : undefined,
    errorMessage ? `${id}-error` : undefined,
  ]
    .filter(Boolean)
    .join(' ')

  return (
    <div className="grid gap-2">
      <label htmlFor={id} className="font-medium text-text">
        {label}
        {required && (
          <span className="ml-2 text-sm text-muted-text">
            (필수)
          </span>
        )}
      </label>
      <input
        id={id}
        required={required}
        aria-invalid={Boolean(errorMessage)}
        aria-describedby={descriptionIds || undefined}
        className={[
          'min-h-11 w-full rounded-input border border-slate-300 bg-surface px-3 text-text',
          'placeholder:text-slate-400 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-primary',
          errorMessage ? 'border-red-600' : '',
          className,
        ].join(' ')}
        {...inputProps}
      />
      {helperText && (
        <p id={`${id}-helper`} className="text-sm text-muted-text">
          {helperText}
        </p>
      )}
      {errorMessage && (
        <p id={`${id}-error`} className="text-sm font-medium text-red-700">
          {errorMessage}
        </p>
      )}
    </div>
  )
}

export default FormField

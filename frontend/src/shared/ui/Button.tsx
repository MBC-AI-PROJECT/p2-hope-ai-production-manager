import { forwardRef, type ButtonHTMLAttributes } from 'react'
import { LoaderCircle } from 'lucide-react'

type ButtonProps = ButtonHTMLAttributes<HTMLButtonElement> & {
  loading?: boolean
}

const Button = forwardRef<HTMLButtonElement, ButtonProps>(
  function Button(
    {
      children,
      className = '',
      disabled = false,
      loading = false,
      type = 'button',
      ...props
    },
    ref,
  ) {
    return (
      <button
        ref={ref}
        type={type}
        disabled={disabled || loading}
        aria-busy={loading || undefined}
        className={[
          'inline-flex min-h-11 items-center justify-center gap-2 rounded-input px-[1.15rem] py-2',
          'bg-primary font-bold text-surface transition-colors hover:bg-blue-800',
          'focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-primary',
          'disabled:cursor-not-allowed disabled:bg-slate-200 disabled:text-slate-500',
          className,
        ].join(' ')}
        {...props}
      >
        {loading && (
          <LoaderCircle aria-hidden="true" className="size-4 animate-spin" />
        )}
        {children}
      </button>
    )
  },
)

export default Button

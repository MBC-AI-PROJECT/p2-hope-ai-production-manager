import type { HTMLAttributes } from 'react'

type CardProps = HTMLAttributes<HTMLDivElement>

function Card({ className = '', ...props }: CardProps) {
  return (
    <div
      className={[
        'rounded-card border border-slate-200 bg-surface shadow-sm',
        className,
      ].join(' ')}
      {...props}
    />
  )
}

export default Card

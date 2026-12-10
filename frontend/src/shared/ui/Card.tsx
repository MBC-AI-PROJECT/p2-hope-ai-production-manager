import type { HTMLAttributes } from 'react'

type CardProps = HTMLAttributes<HTMLDivElement>

function Card({ className = '', ...props }: CardProps) {
  return (
    <div
      className={[
        'hope-card rounded-card border border-slate-200 bg-surface',
        className,
      ].join(' ')}
      {...props}
    />
  )
}

export default Card

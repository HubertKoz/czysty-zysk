import { Button } from '@/components/ui/button'

export default function CategoryPill({ label, active, onClick }) {
  return (
    <Button
      onClick={onClick}
      variant={active ? 'default' : 'outline'}
      size="sm"
      className="rounded-full text-xs h-7"
    >
      {label}
    </Button>
  )
}

import { useState } from 'react'
import {
  Dialog, DialogContent, DialogHeader, DialogTitle, DialogFooter,
} from '@/components/ui/dialog'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'

const DISTRICTS = ['Śródmieście', 'Biegonice', 'Falkowa', 'Wólki', 'Zawada', 'Kamienica', 'Kaduk', 'Dąbrówka', 'Nowy Sącz']

export default function EditProfileModal({ profile, open, onClose, onSave }) {
  const [name, setName]         = useState(profile.name)
  const [district, setDistrict] = useState(profile.district)

  const handleSave = () => onSave(name, district)

  return (
    <Dialog open={open} onOpenChange={onClose}>
      <DialogContent className="max-w-sm">
        <DialogHeader>
          <DialogTitle>Edytuj Profil</DialogTitle>
        </DialogHeader>

        <div className="flex flex-col gap-4">
          <div>
            <label className="text-xs text-muted-foreground mb-1.5 block">Nazwa</label>
            <Input
              value={name}
              onChange={e => setName(e.target.value)}
              maxLength={30}
            />
          </div>

          <div>
            <label className="text-xs text-muted-foreground mb-1.5 block">Dzielnica</label>
            <Select value={district} onValueChange={setDistrict}>
              <SelectTrigger>
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                {DISTRICTS.map(d => (
                  <SelectItem key={d} value={d}>{d}</SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>
        </div>

        <DialogFooter>
          <Button variant="outline" onClick={onClose}>Anuluj</Button>
          <Button onClick={handleSave}>Zapisz</Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}

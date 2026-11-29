import { useState } from 'react'
import { MapPin, Pencil, Coins, FileText, Sprout, Medal, Trophy, Lightbulb } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Card, CardContent } from '@/components/ui/card'
import { Tabs, TabsList, TabsTrigger, TabsContent } from '@/components/ui/tabs'
import { Separator } from '@/components/ui/separator'
import EkoGarden, { TREE_STAGES } from '../components/profile/EkoGarden.jsx'
import AchievementCard from '../components/profile/AchievementCard.jsx'
import Leaderboard from '../components/profile/Leaderboard.jsx'
import CommunityImpact from '../components/profile/CommunityImpact.jsx'
import EditProfileModal from '../components/profile/EditProfileModal.jsx'
import LocalInitiatives from '../components/profile/LocalInitiatives.jsx'
import { useProfile } from '../hooks/useProfile.js'

const BORDER = 'rgba(255,255,255,0.08)'

export default function ProfilePage() {
  const { profile, leaderboard, communityStats, loading, saveProfile } = useProfile()
  const [editOpen, setEditOpen] = useState(false)

  const handleSave = async (name, district) => {
    try {
      await saveProfile(name, district)
      setEditOpen(false)
    } catch (e) {
      console.error(e)
    }
  }

  if (loading) {
    return (
      <div style={{ textAlign: 'center', padding: 80, color: '#8b949e' }}>
        <Sprout size={32} color="#3fb950" style={{ margin: '0 auto 16px' }} />
        Ładowanie profilu...
      </div>
    )
  }

  if (!profile) {
    return <div style={{ textAlign: 'center', padding: 60, color: '#f85149' }}>Błąd ładowania profilu.</div>
  }

  const TreeStageIcon = TREE_STAGES[Math.min(profile.tree_stage, 7)]?.Icon

  return (
    <div style={{ maxWidth: 800, margin: '0 auto', padding: '24px 16px' }}>

      {editOpen && (
        <EditProfileModal
          profile={profile}
          open={editOpen}
          onClose={() => setEditOpen(false)}
          onSave={handleSave}
        />
      )}

      <Card className="mb-5">
        <CardContent className="p-5 flex items-center gap-4 flex-wrap">
          <div style={{
            width: 60, height: 60, borderRadius: '50%',
            background: 'linear-gradient(135deg, #58a6ff33, #3fb95033)',
            border: '2px solid #58a6ff44',
            display: 'flex', alignItems: 'center', justifyContent: 'center', flexShrink: 0,
          }}>
            {TreeStageIcon && <TreeStageIcon size={28} color="#3fb950" />}
          </div>

          <div style={{ flex: 1, minWidth: 0 }}>
            <div style={{ fontSize: 18, fontWeight: 700, color: '#e8eaf0', marginBottom: 2 }}>
              {profile.name}
            </div>
            <div style={{ display: 'flex', alignItems: 'center', gap: 4, fontSize: 13, color: '#8b949e' }}>
              <MapPin size={12} /> {profile.district} · {profile.rank}
            </div>
          </div>

          <div style={{ display: 'flex', gap: 16, flexWrap: 'wrap', alignItems: 'center' }}>
            <div style={{ textAlign: 'center' }}>
              <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 4, fontSize: 18, fontWeight: 700, color: '#e3b341' }}>
                <Coins size={16} /> {profile.coins.toLocaleString('pl-PL')}
              </div>
              <div style={{ fontSize: 11, color: '#484f58' }}>Eko-Coiny</div>
            </div>
            <div style={{ textAlign: 'center' }}>
              <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 4, fontSize: 18, fontWeight: 700, color: '#58a6ff' }}>
                <FileText size={16} /> {profile.completed_articles?.length ?? 0}
              </div>
              <div style={{ fontSize: 11, color: '#484f58' }}>Artykuły</div>
            </div>
            <Button variant="outline" size="sm" onClick={() => setEditOpen(true)} className="gap-1.5">
              <Pencil size={13} /> Edytuj
            </Button>
          </div>
        </CardContent>
      </Card>

      <Tabs defaultValue="garden">
        <TabsList className="w-full mb-4 bg-secondary">
          <TabsTrigger value="garden"       className="flex-1 gap-1.5 text-xs data-[state=active]:text-primary">
            <Sprout size={13} /> Ogród
          </TabsTrigger>
          <TabsTrigger value="achievements" className="flex-1 gap-1.5 text-xs data-[state=active]:text-primary">
            <Medal size={13} /> Osiągnięcia
          </TabsTrigger>
          <TabsTrigger value="leaderboard"  className="flex-1 gap-1.5 text-xs data-[state=active]:text-primary">
            <Trophy size={13} /> Ranking
          </TabsTrigger>
          <TabsTrigger value="inicjatywy"   className="flex-1 gap-1.5 text-xs data-[state=active]:text-primary">
            <Lightbulb size={13} /> Inicjatywy
          </TabsTrigger>
        </TabsList>

        <TabsContent value="garden">
          <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
            <EkoGarden stage={profile.tree_stage} coins={profile.coins} rank={profile.rank} />

            {profile.transactions?.length > 0 && (
              <Card>
                <div style={{ padding: '12px 18px', borderBottom: `1px solid ${BORDER}`, fontSize: 13, fontWeight: 600, color: '#e8eaf0' }}>
                  Historia aktywności
                </div>
                {profile.transactions.slice().reverse().map((tx, i) => (
                  <div key={i}>
                    <div style={{
                      display: 'flex', justifyContent: 'space-between', alignItems: 'center',
                      padding: '10px 18px',
                    }}>
                      <div>
                        <div style={{ fontSize: 13, color: '#c9d1d9' }}>{tx.reason}</div>
                        <div style={{ fontSize: 11, color: '#484f58' }}>
                          {new Date(tx.timestamp).toLocaleDateString('pl-PL', { day: '2-digit', month: 'short', hour: '2-digit', minute: '2-digit' })}
                        </div>
                      </div>
                      <span style={{ display: 'flex', alignItems: 'center', gap: 4, fontSize: 14, fontWeight: 600, color: '#e3b341' }}>
                        <Coins size={13} /> +{tx.coins}
                      </span>
                    </div>
                    {i < profile.transactions.length - 1 && <Separator />}
                  </div>
                ))}
              </Card>
            )}

            {communityStats && <CommunityImpact stats={communityStats} />}
          </div>
        </TabsContent>

        <TabsContent value="achievements">
          <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
            <div style={{ fontSize: 13, color: '#8b949e', marginBottom: 4 }}>
              Zdobyte: {profile.achievements?.filter(a => a.unlocked).length} / {profile.achievements?.length}
            </div>
            {profile.achievements?.map(a => (
              <AchievementCard key={a.id} achievement={a} />
            ))}
          </div>
        </TabsContent>

        <TabsContent value="leaderboard">
          {leaderboard && (
            <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
              <Leaderboard global={leaderboard.global} player={leaderboard.player} />
              {communityStats && <CommunityImpact stats={communityStats} />}
            </div>
          )}
        </TabsContent>

        <TabsContent value="inicjatywy">
          <LocalInitiatives />
        </TabsContent>
      </Tabs>
    </div>
  )
}

$ErrorActionPreference='Stop'
$cases=@(
 @{name='First Working days answer'; prior=$null; basis=''; days=5; current='Working days'; expected=$false},
 @{name='First Calendar days answer'; prior=$null; basis=''; days=2.5; current='Calendar days'; expected=$false},
 @{name='Repeated identical answer'; prior=5; basis='Working days'; days=5; current='Working days'; expected=$false},
 @{name='Changed days conflict'; prior=5; basis='Working days'; days=6; current='Working days'; expected=$true},
 @{name='Changed basis conflict'; prior=5; basis='Working days'; days=5; current='Calendar days'; expected=$true},
 @{name='Fractional same days accepted'; prior=2.5; basis='Calendar days'; days=2.5; current='Calendar days'; expected=$false}
)
$results=foreach($c in $cases){
 $old=($null -ne $c.prior -and $c.prior -ne $c.days) -or $c.basis -ne $c.current
 $fixed=$null -ne $c.prior -and ($c.prior -ne $c.days -or $c.basis -ne $c.current)
 if($fixed -ne $c.expected){throw $c.name}
 [pscustomobject]@{name=$c.name;before_conflict=$old;after_conflict=$fixed;passed=$true}
}
$results | ConvertTo-Json
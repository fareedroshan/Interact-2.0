"""
Windows Server 2022 DNS PowerShell Cmdlets Library
==================================================
Comprehensive library of DNS management cmdlets organized by category.

Categories:
- Zone Management
- Record Management
- Forwarders
- DNSSEC
- Active Directory Integration
- Monitoring & Diagnostics
- Cache Management
- DNS Policies
- Root Hints

Author: AI Network Agent
Date: December 2025
"""

# Comprehensive DNS Cmdlets organized by functional category
DNS_CMDLETS = {
    "zone_management": {
        "description": "DNS Zone Management Operations",
        "cmdlets": {
            "list_zones": {
                "cmdlet": "Get-DnsServerZone",
                "description": "List all DNS zones on the server",
                "example": "Get-DnsServerZone"
            },
            "get_zone_details": {
                "cmdlet": "Get-DnsServerZone -Name {zone}",
                "description": "Get detailed information about a specific zone",
                "parameters": ["zone"],
                "example": "Get-DnsServerZone -Name 'contoso.com'"
            },
            "create_primary_zone": {
                "cmdlet": "Add-DnsServerPrimaryZone -Name {zone} -ReplicationScope Domain -DynamicUpdate Secure",
                "description": "Create AD-integrated primary zone with secure dynamic updates",
                "parameters": ["zone"],
                "example": "Add-DnsServerPrimaryZone -Name 'contoso.com' -ReplicationScope Domain -DynamicUpdate Secure"
            },
            "create_primary_zone_file": {
                "cmdlet": "Add-DnsServerPrimaryZone -Name {zone} -ZoneFile {zone}.dns",
                "description": "Create file-based primary zone",
                "parameters": ["zone"],
                "example": "Add-DnsServerPrimaryZone -Name 'contoso.com' -ZoneFile 'contoso.com.dns'"
            },
            "create_secondary_zone": {
                "cmdlet": "Add-DnsServerSecondaryZone -Name {zone} -MasterServers {masters} -ZoneFile {zone}.dns",
                "description": "Create secondary zone",
                "parameters": ["zone", "masters"],
                "example": "Add-DnsServerSecondaryZone -Name 'contoso.com' -MasterServers '192.168.1.10' -ZoneFile 'contoso.com.dns'"
            },
            "create_stub_zone": {
                "cmdlet": "Add-DnsServerStubZone -Name {zone} -MasterServers {masters} -ReplicationScope Domain",
                "description": "Create stub zone for delegation",
                "parameters": ["zone", "masters"],
                "example": "Add-DnsServerStubZone -Name 'contoso.com' -MasterServers '192.168.1.10' -ReplicationScope Domain"
            },
            "delete_zone": {
                "cmdlet": "Remove-DnsServerZone -Name {zone} -Force",
                "description": "Delete a DNS zone",
                "parameters": ["zone"],
                "example": "Remove-DnsServerZone -Name 'contoso.com' -Force"
            },
            "enable_zone": {
                "cmdlet": "Set-DnsServerZone -Name {zone} -Disabled $false",
                "description": "Enable a disabled zone",
                "parameters": ["zone"],
                "example": "Set-DnsServerZone -Name 'contoso.com' -Disabled $false"
            },
            "disable_zone": {
                "cmdlet": "Set-DnsServerZone -Name {zone} -Disabled $true",
                "description": "Disable a zone",
                "parameters": ["zone"],
                "example": "Set-DnsServerZone -Name 'contoso.com' -Disabled $true"
            },
            "convert_to_ad_integrated": {
                "cmdlet": "ConvertTo-DnsServerPrimaryZone -Name {zone} -ReplicationScope Domain",
                "description": "Convert file-based zone to AD-integrated",
                "parameters": ["zone"],
                "example": "ConvertTo-DnsServerPrimaryZone -Name 'contoso.com' -ReplicationScope Domain"
            }
        }
    },

    "record_management": {
        "description": "DNS Resource Record Management",
        "cmdlets": {
            "list_records": {
                "cmdlet": "Get-DnsServerResourceRecord -ZoneName {zone}",
                "description": "List all records in a zone",
                "parameters": ["zone"],
                "example": "Get-DnsServerResourceRecord -ZoneName 'contoso.com'"
            },
            "list_records_by_type": {
                "cmdlet": "Get-DnsServerResourceRecord -ZoneName {zone} -RRType {type}",
                "description": "List records of specific type (A, AAAA, CNAME, MX, etc.)",
                "parameters": ["zone", "type"],
                "example": "Get-DnsServerResourceRecord -ZoneName 'contoso.com' -RRType 'A'"
            },
            "add_a_record": {
                "cmdlet": "Add-DnsServerResourceRecordA -Name {name} -ZoneName {zone} -IPv4Address {ip} -TimeToLive 01:00:00",
                "description": "Add A record (IPv4)",
                "parameters": ["name", "zone", "ip"],
                "example": "Add-DnsServerResourceRecordA -Name 'server1' -ZoneName 'contoso.com' -IPv4Address '192.168.1.100' -TimeToLive 01:00:00"
            },
            "add_aaaa_record": {
                "cmdlet": "Add-DnsServerResourceRecordAAAA -Name {name} -ZoneName {zone} -IPv6Address {ip}",
                "description": "Add AAAA record (IPv6)",
                "parameters": ["name", "zone", "ip"],
                "example": "Add-DnsServerResourceRecordAAAA -Name 'server1' -ZoneName 'contoso.com' -IPv6Address '2001:db8::1'"
            },
            "add_cname_record": {
                "cmdlet": "Add-DnsServerResourceRecordCName -Name {alias} -ZoneName {zone} -HostNameAlias {target}",
                "description": "Add CNAME record (alias)",
                "parameters": ["alias", "zone", "target"],
                "example": "Add-DnsServerResourceRecordCName -Name 'www' -ZoneName 'contoso.com' -HostNameAlias 'server1.contoso.com.'"
            },
            "add_ptr_record": {
                "cmdlet": "Add-DnsServerResourceRecordPtr -Name {name} -ZoneName {zone} -PtrDomainName {domain}",
                "description": "Add PTR record (reverse DNS)",
                "parameters": ["name", "zone", "domain"],
                "example": "Add-DnsServerResourceRecordPtr -Name '100' -ZoneName '1.168.192.in-addr.arpa' -PtrDomainName 'server1.contoso.com.'"
            },
            "add_mx_record": {
                "cmdlet": "Add-DnsServerResourceRecordMX -Name {name} -ZoneName {zone} -MailExchange {mx} -Preference {priority}",
                "description": "Add MX record (mail exchanger)",
                "parameters": ["name", "zone", "mx", "priority"],
                "example": "Add-DnsServerResourceRecordMX -Name '@' -ZoneName 'contoso.com' -MailExchange 'mail.contoso.com.' -Preference 10"
            },
            "add_txt_record": {
                "cmdlet": "Add-DnsServerResourceRecord -ZoneName {zone} -Name {name} -Txt -DescriptiveText {text}",
                "description": "Add TXT record",
                "parameters": ["zone", "name", "text"],
                "example": "Add-DnsServerResourceRecord -ZoneName 'contoso.com' -Name '@' -Txt -DescriptiveText 'v=spf1 mx -all'"
            },
            "add_srv_record": {
                "cmdlet": "Add-DnsServerResourceRecord -ZoneName {zone} -Name {name} -Srv -DomainName {target} -Port {port} -Priority {priority} -Weight {weight}",
                "description": "Add SRV record (service locator)",
                "parameters": ["zone", "name", "target", "port", "priority", "weight"],
                "example": "Add-DnsServerResourceRecord -ZoneName 'contoso.com' -Name '_ldap._tcp' -Srv -DomainName 'dc1.contoso.com' -Port 389 -Priority 0 -Weight 100"
            },
            "remove_record": {
                "cmdlet": "Remove-DnsServerResourceRecord -ZoneName {zone} -RRType {type} -Name {name} -Force",
                "description": "Remove a DNS record",
                "parameters": ["zone", "type", "name"],
                "example": "Remove-DnsServerResourceRecord -ZoneName 'contoso.com' -RRType 'A' -Name 'server1' -Force"
            },
            "update_record_ttl": {
                "cmdlet": "$record = Get-DnsServerResourceRecord -ZoneName {zone} -Name {name}; $record.TimeToLive = [TimeSpan]::FromHours({hours}); Set-DnsServerResourceRecord -ZoneName {zone} -OldInputObject $record -NewInputObject $record",
                "description": "Update record TTL",
                "parameters": ["zone", "name", "hours"],
                "example": "Update TTL to 2 hours for specific record"
            }
        }
    },

    "forwarders": {
        "description": "DNS Forwarder Configuration",
        "cmdlets": {
            "get_forwarders": {
                "cmdlet": "Get-DnsServerForwarder",
                "description": "List all configured forwarders",
                "example": "Get-DnsServerForwarder"
            },
            "add_forwarder": {
                "cmdlet": "Add-DnsServerForwarder -IPAddress {ip}",
                "description": "Add a DNS forwarder",
                "parameters": ["ip"],
                "example": "Add-DnsServerForwarder -IPAddress '8.8.8.8'"
            },
            "remove_forwarder": {
                "cmdlet": "Remove-DnsServerForwarder -IPAddress {ip} -Force",
                "description": "Remove a DNS forwarder",
                "parameters": ["ip"],
                "example": "Remove-DnsServerForwarder -IPAddress '8.8.8.8' -Force"
            },
            "set_forwarder_timeout": {
                "cmdlet": "Set-DnsServerForwarder -Timeout {seconds}",
                "description": "Set forwarder timeout",
                "parameters": ["seconds"],
                "example": "Set-DnsServerForwarder -Timeout 5"
            },
            "add_conditional_forwarder": {
                "cmdlet": "Add-DnsServerConditionalForwarderZone -Name {zone} -MasterServers {servers} -ReplicationScope Domain",
                "description": "Add conditional forwarder for specific domain",
                "parameters": ["zone", "servers"],
                "example": "Add-DnsServerConditionalForwarderZone -Name 'external.com' -MasterServers '10.0.0.1' -ReplicationScope Domain"
            },
            "remove_conditional_forwarder": {
                "cmdlet": "Remove-DnsServerZone -Name {zone} -Force",
                "description": "Remove conditional forwarder zone",
                "parameters": ["zone"],
                "example": "Remove-DnsServerZone -Name 'external.com' -Force"
            }
        }
    },

    "dnssec": {
        "description": "DNSSEC (DNS Security Extensions)",
        "cmdlets": {
            "get_dnssec_settings": {
                "cmdlet": "Get-DnsServerDnsSecZoneSetting -ZoneName {zone}",
                "description": "Get DNSSEC settings for a zone",
                "parameters": ["zone"],
                "example": "Get-DnsServerDnsSecZoneSetting -ZoneName 'contoso.com'"
            },
            "add_ksk": {
                "cmdlet": "Add-DnsServerSigningKey -ZoneName {zone} -Type KeySigningKey -CryptoAlgorithm RsaSha256",
                "description": "Add Key Signing Key (KSK)",
                "parameters": ["zone"],
                "example": "Add-DnsServerSigningKey -ZoneName 'contoso.com' -Type KeySigningKey -CryptoAlgorithm RsaSha256"
            },
            "add_zsk": {
                "cmdlet": "Add-DnsServerSigningKey -ZoneName {zone} -Type ZoneSigningKey -CryptoAlgorithm RsaSha256",
                "description": "Add Zone Signing Key (ZSK)",
                "parameters": ["zone"],
                "example": "Add-DnsServerSigningKey -ZoneName 'contoso.com' -Type ZoneSigningKey -CryptoAlgorithm RsaSha256"
            },
            "enable_signing": {
                "cmdlet": "Enable-DnsServerSigningKeyRollover -ZoneName {zone}",
                "description": "Enable DNSSEC zone signing",
                "parameters": ["zone"],
                "example": "Enable-DnsServerSigningKeyRollover -ZoneName 'contoso.com'"
            },
            "disable_signing": {
                "cmdlet": "Disable-DnsServerSigningKeyRollover -ZoneName {zone}",
                "description": "Disable DNSSEC zone signing",
                "parameters": ["zone"],
                "example": "Disable-DnsServerSigningKeyRollover -ZoneName 'contoso.com'"
            },
            "get_signing_keys": {
                "cmdlet": "Get-DnsServerSigningKey -ZoneName {zone}",
                "description": "List all signing keys for a zone",
                "parameters": ["zone"],
                "example": "Get-DnsServerSigningKey -ZoneName 'contoso.com'"
            }
        }
    },

    "active_directory": {
        "description": "Active Directory Integrated DNS",
        "cmdlets": {
            "list_ad_zones": {
                "cmdlet": "Get-DnsServerZone | Where-Object {$_.IsDsIntegrated -eq $true}",
                "description": "List all AD-integrated zones",
                "example": "Get-DnsServerZone | Where-Object {$_.IsDsIntegrated -eq $true}"
            },
            "enable_secure_updates": {
                "cmdlet": "Set-DnsServerPrimaryZone -Name {zone} -DynamicUpdate Secure",
                "description": "Enable secure dynamic updates (AD only)",
                "parameters": ["zone"],
                "example": "Set-DnsServerPrimaryZone -Name 'contoso.com' -DynamicUpdate Secure"
            },
            "enable_nonsecure_updates": {
                "cmdlet": "Set-DnsServerPrimaryZone -Name {zone} -DynamicUpdate NonsecureAndSecure",
                "description": "Allow both secure and non-secure updates",
                "parameters": ["zone"],
                "example": "Set-DnsServerPrimaryZone -Name 'contoso.com' -DynamicUpdate NonsecureAndSecure"
            },
            "disable_dynamic_updates": {
                "cmdlet": "Set-DnsServerPrimaryZone -Name {zone} -DynamicUpdate None",
                "description": "Disable dynamic DNS updates",
                "parameters": ["zone"],
                "example": "Set-DnsServerPrimaryZone -Name 'contoso.com' -DynamicUpdate None"
            },
            "enable_scavenging": {
                "cmdlet": "Set-DnsServerZoneAging -ZoneName {zone} -Aging $true -ScavengeServers {server}",
                "description": "Enable DNS scavenging for stale records",
                "parameters": ["zone", "server"],
                "example": "Set-DnsServerZoneAging -ZoneName 'contoso.com' -Aging $true -ScavengeServers 'dc1.contoso.com'"
            },
            "start_scavenging": {
                "cmdlet": "Start-DnsServerScavenging",
                "description": "Manually start DNS scavenging",
                "example": "Start-DnsServerScavenging"
            },
            "set_zone_replication": {
                "cmdlet": "Set-DnsServerPrimaryZone -Name {zone} -ReplicationScope {scope}",
                "description": "Set AD replication scope (Domain, Forest, Legacy, Custom)",
                "parameters": ["zone", "scope"],
                "example": "Set-DnsServerPrimaryZone -Name 'contoso.com' -ReplicationScope 'Forest'"
            }
        }
    },

    "monitoring": {
        "description": "DNS Monitoring and Diagnostics",
        "cmdlets": {
            "get_statistics": {
                "cmdlet": "Get-DnsServerStatistics",
                "description": "Get comprehensive DNS server statistics",
                "example": "Get-DnsServerStatistics"
            },
            "get_service_status": {
                "cmdlet": "Get-Service -Name DNS",
                "description": "Check DNS service status",
                "example": "Get-Service -Name DNS"
            },
            "restart_service": {
                "cmdlet": "Restart-Service -Name DNS -Force",
                "description": "Restart DNS service",
                "example": "Restart-Service -Name DNS -Force"
            },
            "test_resolution": {
                "cmdlet": "Resolve-DnsName -Name {name} -Server localhost",
                "description": "Test DNS resolution locally",
                "parameters": ["name"],
                "example": "Resolve-DnsName -Name 'www.contoso.com' -Server localhost"
            },
            "test_dns_server": {
                "cmdlet": "Test-DnsServer -IPAddress {ip}",
                "description": "Run DNS server diagnostics",
                "parameters": ["ip"],
                "example": "Test-DnsServer -IPAddress '127.0.0.1'"
            },
            "get_event_log": {
                "cmdlet": "Get-EventLog -LogName 'DNS Server' -Newest {count}",
                "description": "Get DNS server event logs",
                "parameters": ["count"],
                "example": "Get-EventLog -LogName 'DNS Server' -Newest 50"
            },
            "get_query_resolution_stats": {
                "cmdlet": "Get-DnsServerStatistics | Select-Object -ExpandProperty QueryResolutionStatistics",
                "description": "Get query resolution statistics",
                "example": "Get-DnsServerStatistics | Select-Object -ExpandProperty QueryResolutionStatistics"
            },
            "show_recursion_stats": {
                "cmdlet": "Get-DnsServerStatistics | Select-Object -ExpandProperty RecursionStatistics",
                "description": "Show recursion statistics",
                "example": "Get-DnsServerStatistics | Select-Object -ExpandProperty RecursionStatistics"
            }
        }
    },

    "cache_management": {
        "description": "DNS Cache Operations",
        "cmdlets": {
            "show_cache": {
                "cmdlet": "Show-DnsServerCache",
                "description": "Display DNS server cache contents",
                "example": "Show-DnsServerCache"
            },
            "clear_cache": {
                "cmdlet": "Clear-DnsServerCache -Force",
                "description": "Clear DNS server cache",
                "example": "Clear-DnsServerCache -Force"
            },
            "get_cache_settings": {
                "cmdlet": "Get-DnsServerCache",
                "description": "Get cache configuration settings",
                "example": "Get-DnsServerCache"
            },
            "set_max_cache_ttl": {
                "cmdlet": "Set-DnsServerCache -MaxTtl {seconds}",
                "description": "Set maximum cache TTL",
                "parameters": ["seconds"],
                "example": "Set-DnsServerCache -MaxTtl 86400"
            }
        }
    },

    "dns_policies": {
        "description": "DNS Policies and Query Resolution",
        "cmdlets": {
            "get_policies": {
                "cmdlet": "Get-DnsServerQueryResolutionPolicy",
                "description": "List all DNS query resolution policies",
                "example": "Get-DnsServerQueryResolutionPolicy"
            },
            "add_query_policy": {
                "cmdlet": "Add-DnsServerQueryResolutionPolicy -Name {name} -Action ALLOW -Fqdn {fqdn} -ZoneName {zone}",
                "description": "Add DNS query resolution policy",
                "parameters": ["name", "fqdn", "zone"],
                "example": "Add-DnsServerQueryResolutionPolicy -Name 'BlockPolicy' -Action ALLOW -Fqdn 'EQ,*.contoso.com' -ZoneName 'contoso.com'"
            },
            "remove_query_policy": {
                "cmdlet": "Remove-DnsServerQueryResolutionPolicy -Name {name} -ZoneName {zone} -Force",
                "description": "Remove DNS query resolution policy",
                "parameters": ["name", "zone"],
                "example": "Remove-DnsServerQueryResolutionPolicy -Name 'BlockPolicy' -ZoneName 'contoso.com' -Force"
            }
        }
    },

    "root_hints": {
        "description": "Root Hints Configuration",
        "cmdlets": {
            "get_root_hints": {
                "cmdlet": "Get-DnsServerRootHint",
                "description": "Get configured root hints",
                "example": "Get-DnsServerRootHint"
            },
            "add_root_hint": {
                "cmdlet": "Add-DnsServerRootHint -NameServer {ns} -IPAddress {ip}",
                "description": "Add root hint server",
                "parameters": ["ns", "ip"],
                "example": "Add-DnsServerRootHint -NameServer 'a.root-servers.net' -IPAddress '198.41.0.4'"
            },
            "import_root_hints": {
                "cmdlet": "Import-DnsServerRootHint -NameServer {server}",
                "description": "Import root hints from another server",
                "parameters": ["server"],
                "example": "Import-DnsServerRootHint -NameServer '192.168.1.1'"
            }
        }
    },

    "server_settings": {
        "description": "DNS Server Global Settings",
        "cmdlets": {
            "get_server_settings": {
                "cmdlet": "Get-DnsServer",
                "description": "Get all DNS server settings",
                "example": "Get-DnsServer"
            },
            "get_server_setting": {
                "cmdlet": "Get-DnsServerSetting -All",
                "description": "Get detailed server configuration",
                "example": "Get-DnsServerSetting -All"
            },
            "enable_recursion": {
                "cmdlet": "Set-DnsServerRecursion -Enable $true",
                "description": "Enable DNS recursion",
                "example": "Set-DnsServerRecursion -Enable $true"
            },
            "disable_recursion": {
                "cmdlet": "Set-DnsServerRecursion -Enable $false",
                "description": "Disable DNS recursion",
                "example": "Set-DnsServerRecursion -Enable $false"
            },
            "set_listening_addresses": {
                "cmdlet": "Set-DnsServerListeningAddress -IPAddress {addresses}",
                "description": "Set DNS server listening IP addresses",
                "parameters": ["addresses"],
                "example": "Set-DnsServerListeningAddress -IPAddress '192.168.1.10','10.0.0.1'"
            }
        }
    }
}


# Quick reference categories for AI command generation
CATEGORY_DESCRIPTIONS = {
    "zone_management": "Creating, modifying, and deleting DNS zones",
    "record_management": "Adding, updating, and removing DNS resource records (A, AAAA, CNAME, MX, TXT, SRV, PTR)",
    "forwarders": "Configuring DNS forwarders and conditional forwarders",
    "dnssec": "DNSSEC configuration, signing keys, and zone signing",
    "active_directory": "AD-integrated zones, dynamic updates, scavenging, replication",
    "monitoring": "DNS statistics, diagnostics, event logs, testing",
    "cache_management": "DNS cache operations and settings",
    "dns_policies": "Query resolution policies and traffic management",
    "root_hints": "Root hint server configuration",
    "server_settings": "Global DNS server configuration"
}


def get_cmdlet_by_operation(operation_name: str, category: str = None):
    """
    Get cmdlet information by operation name.

    Args:
        operation_name: Name of the operation (e.g., 'add_a_record')
        category: Optional category to search in

    Returns:
        Dict with cmdlet information or None
    """
    if category and category in DNS_CMDLETS:
        return DNS_CMDLETS[category]["cmdlets"].get(operation_name)

    # Search all categories
    for cat in DNS_CMDLETS.values():
        if operation_name in cat["cmdlets"]:
            return cat["cmdlets"][operation_name]

    return None


def list_all_operations():
    """List all available DNS operations."""
    operations = []
    for category, cat_data in DNS_CMDLETS.items():
        for op_name, op_data in cat_data["cmdlets"].items():
            operations.append({
                "category": category,
                "operation": op_name,
                "description": op_data["description"]
            })
    return operations


if __name__ == "__main__":
    print("Windows Server DNS Cmdlets Library")
    print("=" * 60)
    print(f"\nTotal Categories: {len(DNS_CMDLETS)}")
    for cat_name, cat_data in DNS_CMDLETS.items():
        print(f"\n{cat_name.upper()}: {len(cat_data['cmdlets'])} cmdlets")
        print(f"  Description: {CATEGORY_DESCRIPTIONS[cat_name]}")
